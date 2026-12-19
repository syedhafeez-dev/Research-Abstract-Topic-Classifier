"""Research Abstract Topic Classifier (AI-56)

Streamlit + Pandas + Groq API.
  1. Upload paper_abstracts.csv and validate it.
  2. Classify papers in batches of 10 (1-3 tags + a 40-word summary each).
  3. Filter, chart and download the tagged results.
  4. Generate a literature-survey paragraph that cites only papers from the CSV.

Run with:  streamlit run app.py
"""

import hashlib
import io
import json
import math
import os
import re
import time
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

# ----------------------------------------------------------------------------
# Settings (change these here if you need to)
# ----------------------------------------------------------------------------
BASE_DIR = Path(__file__).parent
PROMPT_DIR = BASE_DIR / "prompts"
PROGRESS_FILE = BASE_DIR / "output" / "progress.json"  # successful papers are saved here

# Groq retired llama-3.3-70b-versatile on 16 Aug 2026. Check the current list at
# https://console.groq.com/docs/models and set GROQ_MODEL in .env to change the model.
DEFAULT_MODEL = "openai/gpt-oss-120b"

BATCH_SIZE = 10          # papers per button click
MIN_PAPERS = 60          # minimum dataset size from the assignment
SUMMARY_WORDS = 40       # summary must have exactly this many words
MAX_TAGS = 3
API_RETRIES = 3          # extra tries for TEMPORARY API errors (rate limit, timeout, ...)
RETRY_DELAYS = [2, 5, 10]  # seconds to wait before each extra try
MAX_WAIT = 30            # never wait longer than this for a rate limit
VALID_ATTEMPTS = 3       # tries to get a valid answer (wrong JSON / tags / word count)
REQUEST_TIMEOUT = 30     # seconds
PAUSE_BETWEEN_PAPERS = 1.0
MAX_ABSTRACT_CHARS = 3000  # very long abstracts are cut before sending
SURVEY_MAX_PAPERS = 15

# Which classification prompt to use: "classify_v1.txt" (first version) or
# "classify_v2.txt" (improved version, see test-log.md).
CLASSIFY_PROMPT_FILE = "classify_v2.txt"

REQUIRED_COLUMNS = ["paper_id", "title", "year", "venue", "abstract", "keywords"]

DEFAULT_TAXONOMY = [
    "Natural Language Processing",
    "Computer Vision",
    "Machine Learning Methods",
    "Healthcare and Biomedical AI",
    "Reinforcement Learning and Robotics",
    "Security and Privacy",
    "Data Mining and Recommender Systems",
    "AI Ethics and Fairness",
    "Other",
]


# ----------------------------------------------------------------------------
# Error types
# ----------------------------------------------------------------------------
class TemporaryAPIError(Exception):
    """API problem that may go away later (rate limit, timeout, no connection)."""


class PermanentAPIError(Exception):
    """This request can never work (for example, it is invalid). Do not retry."""


class FatalAPIError(PermanentAPIError):
    """Wrong API key or model name. Every paper would fail, so the batch stops."""


class InvalidOutputError(Exception):
    """The AI answered, but the answer broke our rules."""


# ----------------------------------------------------------------------------
# Prompts, API key, Groq client
# ----------------------------------------------------------------------------
def load_prompt(file_name):
    path = PROMPT_DIR / file_name

    print("DEBUG PROMPT DIR:", PROMPT_DIR.resolve())
    print("DEBUG PROMPT PATH:", path.resolve())
    print("DEBUG FILE EXISTS:", path.exists())

    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")

    return path.read_text(encoding="utf-8").strip()

def get_model():
    return os.getenv("GROQ_MODEL", "").strip() or DEFAULT_MODEL


def get_api_key():
    """Read GROQ_API_KEY from .env / environment first, then from Streamlit secrets."""
    load_dotenv(BASE_DIR / ".env")
    key = os.getenv("GROQ_API_KEY")
    if not key:
        try:
            key = st.secrets.get("GROQ_API_KEY")
        except Exception:  # no secrets file exists
            key = None
    if not key or not str(key).strip() or "your_groq_api_key" in str(key):
        return None
    return str(key).strip()


def make_client(api_key):
    from groq import Groq  # imported here so the rest of the app works without it

    # max_retries=0: we do our own bounded retries so nothing is hidden.
    return Groq(api_key=api_key, timeout=REQUEST_TIMEOUT, max_retries=0)


# ----------------------------------------------------------------------------
# Calling Groq with bounded retries
# ----------------------------------------------------------------------------
def retry_after_seconds(error):
    """Read the 'retry-after' header from a rate-limit error, if there is one."""
    try:
        value = error.response.headers.get("retry-after")
        return float(value) if value is not None else None
    except Exception:
        return None


def classify_api_error(error):
    """Return 'fatal', 'permanent' or 'temporary' for an exception from the API."""
    status = getattr(error, "status_code", None)
    if status in (401, 403, 404):
        return "fatal"        # bad key, no permission, or model not found
    if status == 429:
        return "temporary"    # rate limit
    if status in (400, 413, 422):
        return "permanent"    # invalid request: retrying cannot help
    return "temporary"        # timeouts, connection errors, 5xx, odd responses


def describe_api_error(error):
    status = getattr(error, "status_code", None)
    if status in (401, 403):
        return "Groq rejected the API key. Check GROQ_API_KEY."
    if status == 404:
        return f"Groq could not find the model '{get_model()}'. Check GROQ_MODEL (see console.groq.com/docs/models)."
    if status == 429:
        return "Groq rate limit reached."
    if status in (400, 413, 422):
        return f"Groq rejected the request ({status}): {str(error)[:200]}"
    if type(error).__name__ == "APITimeoutError" or isinstance(error, TimeoutError):
        return "The request to Groq timed out."
    if type(error).__name__ == "APIConnectionError" or isinstance(error, ConnectionError):
        return "Could not connect to Groq. Check your internet connection."
    if status and status >= 500:
        return f"Groq server error ({status})."
    return f"{type(error).__name__}: {str(error)[:200]}"


def call_groq(client, messages, max_tokens=2000, sleep=time.sleep):
    """Send one chat request and return the reply text.

    Temporary errors are retried up to API_RETRIES times with waiting.
    Permanent errors are raised immediately (no pointless retries).
    """
    kwargs = dict(
        model=get_model(),
        messages=messages,
        temperature=0.2,
        max_tokens=max_tokens,
    )
    if get_model().startswith("openai/gpt-oss"):
        kwargs["reasoning_effort"] = "low"  # keeps the hidden reasoning short and cheap

    problem = "unknown problem"
    for attempt in range(API_RETRIES + 1):
        wait = RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)]
        try:
            response = client.chat.completions.create(**kwargs)
            text = response.choices[0].message.content
        except Exception as error:  # noqa: BLE001 - we classify every error type below
            kind = classify_api_error(error)
            if kind == "fatal":
                raise FatalAPIError(describe_api_error(error)) from error
            if kind == "permanent":
                raise PermanentAPIError(describe_api_error(error)) from error
            problem = describe_api_error(error)
            advised = retry_after_seconds(error)
            if advised is not None:
                if advised > MAX_WAIT:
                    raise TemporaryAPIError(
                        f"{problem} Groq asks you to wait {int(advised)} seconds. Try again later."
                    ) from error
                wait = max(wait, advised)
        else:
            if text and text.strip():
                return text.strip()
            problem = "Groq returned an empty answer."
        if attempt < API_RETRIES:
            sleep(wait)
    raise TemporaryAPIError(f"{problem} (gave up after {API_RETRIES + 1} tries)")


# ----------------------------------------------------------------------------
# CSV reading and validation
# ----------------------------------------------------------------------------
def validate_dataframe(df):
    """Return a list of problems found in the data (empty list = data is fine)."""
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        return [f"Missing required column(s): {', '.join(missing)}. "
                f"The file must have: {', '.join(REQUIRED_COLUMNS)}."]
    if len(df) == 0:
        return ["The file has column headings but no papers (no data rows)."]

    problems = []

    def rows_text(mask):
        rows = [str(i + 2) for i in df.index[mask]]  # +2: header is line 1
        shown = ", ".join(rows[:10])
        return shown + (" ..." if len(rows) > 10 else "")

    mask = df["paper_id"] == ""
    if mask.any():
        problems.append(f"{int(mask.sum())} row(s) have a missing paper_id (CSV line {rows_text(mask)}).")
    mask = (df["paper_id"] != "") & df["paper_id"].duplicated(keep=False)
    if mask.any():
        ids = sorted(set(df.loc[mask, "paper_id"]))
        problems.append(f"Duplicate paper_id values: {', '.join(ids[:10])}.")
    mask = df["abstract"] == ""
    if mask.any():
        problems.append(f"{int(mask.sum())} row(s) have an empty abstract (CSV line {rows_text(mask)}).")
    years = pd.to_numeric(df["year"], errors="coerce")
    mask = years.isna() | (years % 1 != 0)
    if mask.any():
        problems.append(f"{int(mask.sum())} row(s) have a year that is not a whole number (CSV line {rows_text(mask)}).")
    return problems


def read_uploaded_csv(uploaded_file):
    """Read an uploaded CSV. Returns (dataframe or None, list of problems)."""
    raw = uploaded_file.getvalue()
    if not raw or not raw.strip():
        return None, ["The uploaded file is empty."]
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, ["The file could not be read. Please save it as UTF-8 CSV."]
    try:
        df = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
    except pd.errors.EmptyDataError:
        return None, ["The uploaded file is empty."]
    except pd.errors.ParserError as error:
        return None, [f"The file is not a valid CSV: {str(error)[:200]}"]

    df.columns = [str(c).strip().lower() for c in df.columns]
    problems = validate_dataframe(df.apply(lambda col: col.str.strip()) if len(df) else df)
    if problems:
        return None, problems
    df = df[REQUIRED_COLUMNS].apply(lambda col: col.str.strip())
    df["year"] = df["year"].astype(float).astype(int)
    return df.reset_index(drop=True), []


# ----------------------------------------------------------------------------
# Validating the AI's answer for one paper
# ----------------------------------------------------------------------------
def count_words(text):
    """Words are separated by whitespace (so 'low-resource' counts as one word)."""
    return len(text.split())


def strip_code_fence(text):
    """Models sometimes wrap JSON in ```json ... ```. Remove only that wrapper."""
    text = text.strip()
    match = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, flags=re.DOTALL)
    return match.group(1) if match else text


def validate_paper_output(raw_text, taxonomy, title, abstract):
    """Check the AI answer. Returns (tags, summary) or raises InvalidOutputError."""
    try:
        data = json.loads(strip_code_fence(raw_text))
    except json.JSONDecodeError:
        raise InvalidOutputError("The answer is not valid JSON.")
    if not isinstance(data, dict):
        raise InvalidOutputError("The JSON must be an object with 'tags' and 'summary'.")

    raw_tags = data.get("tags")
    if not isinstance(raw_tags, list) or not all(isinstance(t, str) for t in raw_tags):
        raise InvalidOutputError("'tags' must be a list of strings.")
    lookup = {t.lower(): t for t in taxonomy}
    tags, unknown = [], []
    for tag in raw_tags:
        canonical = lookup.get(tag.strip().lower())
        if canonical is None:
            unknown.append(tag)
        elif canonical not in tags:
            tags.append(canonical)
    if unknown:
        raise InvalidOutputError(f"These tags are not in the taxonomy: {unknown}. Use only the listed tags.")
    if not 1 <= len(tags) <= MAX_TAGS:
        raise InvalidOutputError(f"There must be 1 to {MAX_TAGS} tags, but there are {len(tags)}.")

    summary = data.get("summary")
    if not isinstance(summary, str):
        raise InvalidOutputError("'summary' must be a string.")
    summary = " ".join(summary.split())
    words = count_words(summary)
    if words != SUMMARY_WORDS:
        raise InvalidOutputError(f"The summary has {words} words but must have exactly {SUMMARY_WORDS}.")

    # Simple faithfulness check: every number in the summary must exist in the paper.
    source = f"{title} {abstract}".lower()
    for number in re.findall(r"\d+(?:[.,]\d+)?", summary):
        if number not in source:
            raise InvalidOutputError(f"The summary contains the number '{number}', which is not in the abstract.")
    return tags, summary


def classify_paper(client, row, taxonomy, sleep=time.sleep):
    """Classify one paper. Returns {'tags': [...], 'summary': '...'} or raises an error."""
    abstract = row["abstract"]
    sent_abstract = abstract
    if len(abstract) > MAX_ABSTRACT_CHARS:
        sent_abstract = abstract[:MAX_ABSTRACT_CHARS] + " [abstract shortened]"

    system = load_prompt(CLASSIFY_PROMPT_FILE).replace(
        "{{TAXONOMY}}", "\n".join(f"- {t}" for t in taxonomy))
    user = (load_prompt("classify_user.txt")
            .replace("{{TITLE}}", row["title"])
            .replace("{{KEYWORDS}}", row["keywords"] or "(none)")
            .replace("{{ABSTRACT}}", sent_abstract))
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]

    last_problem = ""
    for _ in range(VALID_ATTEMPTS):
        raw = call_groq(client, messages, max_tokens=2000, sleep=sleep)
        try:
            tags, summary = validate_paper_output(raw, taxonomy, row["title"], abstract)
            return {"tags": tags, "summary": summary}
        except InvalidOutputError as error:
            last_problem = str(error)
            fix = load_prompt("correction.txt").replace("{{PROBLEM}}", last_problem)
            messages = messages + [{"role": "assistant", "content": raw},
                                   {"role": "user", "content": fix}]
    raise InvalidOutputError(f"Still invalid after {VALID_ATTEMPTS} tries. Last problem: {last_problem}")


# ----------------------------------------------------------------------------
# Saving progress (so successful papers are never lost or repeated)
# ----------------------------------------------------------------------------
def paper_signature(row, taxonomy):
    """A fingerprint of everything that affects a paper's result.
    If the paper, the taxonomy or the prompt changes, the old result is not reused."""
    text = "|".join([row["paper_id"], row["title"], row["abstract"], row["keywords"],
                     CLASSIFY_PROMPT_FILE] + sorted(taxonomy))
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


def load_progress(path=None):
    path = path or PROGRESS_FILE
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return dict(data.get("records", {})), dict(data.get("errors", {}))
    except (OSError, ValueError, AttributeError):
        return {}, {}


def save_progress(records, errors, path=None):
    """Write progress to disk. Returns True if it worked."""
    path = Path(path or PROGRESS_FILE)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps({"records": records, "errors": errors}, indent=1), encoding="utf-8")
        os.replace(temp, path)  # replace in one step so the file is never half-written
        return True
    except OSError:
        return False


# ----------------------------------------------------------------------------
# Batch logic
# ----------------------------------------------------------------------------
def get_signatures(df, taxonomy):
    return {row["paper_id"]: paper_signature(row, taxonomy) for _, row in df.iterrows()}


def get_done_ids(df, records, sigs):
    return [p for p in df["paper_id"] if p in records and records[p].get("sig") == sigs[p]]


def get_batch_ids(df, records, errors, sigs, batch_size=BATCH_SIZE):
    """Next papers to process: failed papers first (retry), then unprocessed ones."""
    done = set(get_done_ids(df, records, sigs))
    failed = [p for p in df["paper_id"] if p not in done and p in errors]
    fresh = [p for p in df["paper_id"] if p not in done and p not in errors]
    return (failed + fresh)[:batch_size]


def get_failed_ids(df, records, errors, sigs):
    done = set(get_done_ids(df, records, sigs))
    return [p for p in df["paper_id"] if p not in done and p in errors]


def process_batch(client, df, batch_ids, taxonomy, records, errors, sigs,
                  on_progress=None, sleep=time.sleep, progress_path=None):
    """Process the given papers one by one.

    * Every success is saved to disk immediately.
    * A failed paper gets its error recorded and the loop continues.
    * Only a wrong API key / model name stops the batch (all papers would fail).
    """
    by_id = {row["paper_id"]: row for _, row in df.iterrows()}
    succeeded, failed, stopped = [], [], None
    for position, pid in enumerate(batch_ids):
        if on_progress:
            on_progress(position, len(batch_ids), pid)
        row = by_id[pid]
        attempts = errors.get(pid, {}).get("attempts", 0) + 1
        try:
            result = classify_paper(client, row, taxonomy, sleep=sleep)
        except FatalAPIError as error:
            errors[pid] = {"message": str(error), "attempts": attempts}
            failed.append(pid)
            stopped = str(error)
            save_progress(records, errors, progress_path)
            break
        except (PermanentAPIError, TemporaryAPIError, InvalidOutputError) as error:
            errors[pid] = {"message": str(error), "attempts": attempts}
            failed.append(pid)
        except Exception as error:  # noqa: BLE001 - never let one paper stop the batch
            errors[pid] = {"message": f"Unexpected error: {type(error).__name__}: {str(error)[:150]}",
                           "attempts": attempts}
            failed.append(pid)
        else:
            records[pid] = {"sig": sigs[pid], "tags": result["tags"], "summary": result["summary"]}
            errors.pop(pid, None)
            succeeded.append(pid)
        save_progress(records, errors, progress_path)  # save after EVERY paper
        if position < len(batch_ids) - 1:
            sleep(PAUSE_BETWEEN_PAPERS)
    return {"succeeded": succeeded, "failed": failed, "stopped": stopped}


def validate_all_results(df, records, sigs, taxonomy):
    """Final check of every paper. Returns a list of problems (empty = all valid)."""
    problems = []
    allowed = set(taxonomy)
    for pid in df["paper_id"]:
        rec = records.get(pid)
        if rec is None or rec.get("sig") != sigs[pid]:
            problems.append(f"{pid}: not classified yet")
        elif not 1 <= len(rec["tags"]) <= MAX_TAGS or not set(rec["tags"]) <= allowed:
            problems.append(f"{pid}: invalid tags")
        elif count_words(rec["summary"]) != SUMMARY_WORDS:
            problems.append(f"{pid}: summary is not {SUMMARY_WORDS} words")
    return problems


# ----------------------------------------------------------------------------
# Pandas calculations (never done by the LLM)
# ----------------------------------------------------------------------------
def build_results_df(df, records, sigs):
    """Join the papers with their tags and summaries (only successfully done papers)."""
    done = get_done_ids(df, records, sigs)
    out = df[df["paper_id"].isin(done)].copy()
    out["tag_list"] = out["paper_id"].map(lambda p: records[p]["tags"])
    out["tags"] = out["tag_list"].map("; ".join)
    out["summary"] = out["paper_id"].map(lambda p: records[p]["summary"])
    out["summary_word_count"] = out["summary"].map(count_words)
    return out.reset_index(drop=True)


def filter_results(results, tags, years):
    out = results
    if tags:
        out = out[out["tag_list"].map(lambda tl: any(t in tl for t in tags))]
    if years:
        out = out[out["year"].isin(years)]
    return out


def tag_trend(results):
    """Table of paper counts: one row per year, one column per tag."""
    if results.empty:
        return pd.DataFrame()
    exploded = results[["year", "tag_list"]].explode("tag_list")
    trend = exploded.groupby(["year", "tag_list"]).size().unstack(fill_value=0).sort_index()
    trend.index = trend.index.astype(str)
    return trend


def count_by(df, column):
    return df.groupby(column).size().reset_index(name="papers").sort_values(
        ["papers", column], ascending=[False, True]) if column == "venue" else \
        df.groupby(column).size().reset_index(name="papers").sort_values(column)


# ----------------------------------------------------------------------------
# Literature survey
# ----------------------------------------------------------------------------
def select_survey_papers(results, tag):
    sub = results[results["tag_list"].map(lambda tl: tag in tl)]
    return sub.sort_values(["year", "paper_id"], ascending=[False, True]).head(SURVEY_MAX_PAPERS)


def validate_survey(text, allowed_ids, all_ids):
    """Check a survey paragraph. Returns the cleaned text or raises InvalidOutputError."""
    text = " ".join(text.split())
    if count_words(text) < 40:
        raise InvalidOutputError("The paragraph is too short.")

    cited = []
    for group in re.findall(r"\[([^\[\]]+)\]", text):
        cited += [c.strip() for c in re.split(r"[,;]", group) if c.strip()]
    if not cited:
        raise InvalidOutputError("The paragraph has no citations in the form [paper_id].")
    fake = sorted({c for c in cited if c not in all_ids})
    if fake:
        raise InvalidOutputError(f"It cites IDs that are not in the uploaded CSV: {fake}.")
    outside = sorted({c for c in cited if c not in allowed_ids})
    if outside:
        raise InvalidOutputError(f"It cites papers that were not given to it for this topic: {outside}.")

    # IDs written without brackets that look like our IDs but do not exist
    for prefix in {m.group() for m in (re.match(r"[A-Za-z]+", i) for i in all_ids) if m}:
        for token in re.findall(rf"\b{re.escape(prefix)}[-_]?\d+\b", text):
            if token not in all_ids:
                raise InvalidOutputError(f"It mentions the ID '{token}', which is not in the uploaded CSV.")

    if re.search(r"\bdoi\b|\b10\.\d{4,9}/\S+|https?://|www\.", text, flags=re.IGNORECASE):
        raise InvalidOutputError("It contains a DOI or a link. These are not in the data.")
    if re.search(r"\bet al\b", text, flags=re.IGNORECASE) or \
       re.search(r"\([A-Z][A-Za-z\-]+(?:\s+(?:and|&)\s+[A-Z][A-Za-z\-]+)?,?\s+(?:19|20)\d{2}\)", text) or \
       re.search(r"\b(?:by|from)\s+[A-Z][a-z]+\s+(?:and\s+[A-Z][a-z]+|et al)", text):
        raise InvalidOutputError("It mentions authors. The data has no author information.")
    return text


def generate_survey(client, tag, papers, all_ids, sleep=time.sleep):
    """Write a survey paragraph about one tag. Returns the validated paragraph."""
    if papers.empty:
        raise InvalidOutputError("There are no tagged papers for this topic.")
    lines = [f"[{r['paper_id']}] ({r['year']}) {r['title']}: {r['summary']}" for _, r in papers.iterrows()]
    system = load_prompt("survey_system.txt")
    user = load_prompt("survey_user.txt").replace("{{TOPIC}}", tag).replace("{{PAPERS}}", "\n".join(lines))
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    allowed = set(papers["paper_id"])

    last_problem = ""
    for _ in range(VALID_ATTEMPTS):
        raw = call_groq(client, messages, max_tokens=2000, sleep=sleep)
        try:
            return validate_survey(raw, allowed, set(all_ids))
        except InvalidOutputError as error:
            last_problem = str(error)
            fix = load_prompt("correction.txt").replace("{{PROBLEM}}", last_problem)
            messages = messages + [{"role": "assistant", "content": raw},
                                   {"role": "user", "content": fix}]
    raise InvalidOutputError(f"The survey was rejected {VALID_ATTEMPTS} times. Last problem: {last_problem}")


# ----------------------------------------------------------------------------
# Streamlit page
# ----------------------------------------------------------------------------
def init_state():
    if "records" not in st.session_state:
        records, errors = load_progress()  # continue from an earlier session, if any
        st.session_state["records"] = records
        st.session_state["errors"] = errors
    st.session_state.setdefault("batch_message", None)
    st.session_state.setdefault("survey", None)


def show_problems(title, problems):
    st.error(title + "\n\n" + "\n".join(f"- {p}" for p in problems))


def main():
    st.set_page_config(page_title="Research Abstract Topic Classifier", layout="wide")
    init_state()
    records = st.session_state["records"]
    errors = st.session_state["errors"]

    st.title("Research Abstract Topic Classifier")
    st.caption(f"AI-56 | Streamlit + Groq + Pandas | model: {get_model()}")

    # ---- 1. Upload and validate ------------------------------------------------
    st.header("1. Upload papers")
    uploaded = st.file_uploader("Upload paper_abstracts.csv", type=["csv"])
    if uploaded is None:
        st.info("Upload a CSV with the columns: " + ", ".join(REQUIRED_COLUMNS))
        st.stop()
    df, problems = read_uploaded_csv(uploaded)
    if problems:
        show_problems("The CSV cannot be used:", problems)
        st.stop()
    if len(df) < MIN_PAPERS:
        st.warning(f"This file has {len(df)} papers. The assignment needs at least {MIN_PAPERS}.")
    total = len(df)

    st.subheader("CSV preview")
    st.dataframe(df)
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Papers per year")
        st.dataframe(df.groupby("year").size().reset_index(name="papers"))
    with col2:
        st.subheader("Papers per venue")
        st.dataframe(df.groupby("venue").size().reset_index(name="papers")
                     .sort_values(["papers", "venue"], ascending=[False, True]))

    # ---- 2. Taxonomy -----------------------------------------------------------
    st.header("2. Topic taxonomy")
    taxonomy_text = st.text_area("One topic tag per line (the AI may only use these tags)",
                                 value="\n".join(DEFAULT_TAXONOMY), height=200)
    taxonomy = []
    for line in taxonomy_text.splitlines():
        line = line.strip()
        if line and line.lower() not in [t.lower() for t in taxonomy]:
            taxonomy.append(line)
    if not taxonomy:
        st.error("Please enter at least one topic tag.")
        st.stop()
    st.caption("If you change the taxonomy, earlier results no longer match it and those papers are processed again.")

    # ---- 3. Batch processing ---------------------------------------------------
    st.header("3. Classify papers in batches")
    sigs = get_signatures(df, taxonomy)
    api_key = get_api_key()
    if not api_key:
        st.error("GROQ_API_KEY was not found. Add it to a .env file (see .env.example) "
                 "or to Streamlit secrets, then reload the page.")

    next_ids = get_batch_ids(df, records, errors, sigs)
    done_ids = get_done_ids(df, records, sigs)
    failed_ids = get_failed_ids(df, records, errors, sigs)
    batches_needed = math.ceil(total / BATCH_SIZE)

    if next_ids:
        retry_count = sum(1 for p in next_ids if p in errors)
        st.write(f"**Next batch:** {len(next_ids)} papers "
                 f"({next_ids[0]} ... {next_ids[-1]})"
                 + (f", including {retry_count} failed paper(s) to retry." if retry_count else "."))
    clicked = st.button(f"Process next batch (up to {BATCH_SIZE} papers)", type="primary",
                        disabled=(not next_ids) or (not api_key))

    if clicked:
        try:
            client = make_client(api_key)
        except Exception as error:  # noqa: BLE001
            st.error(f"Could not start the Groq client: {error}. Did you run 'pip install -r requirements.txt'?")
            st.stop()
        bar = st.progress(0.0, text="Starting batch...")

        def on_progress(position, count, pid):
            bar.progress(position / count, text=f"Processing {pid} ({position + 1} of {count})")

        outcome = process_batch(client, df, next_ids, taxonomy, records, errors, sigs, on_progress)
        bar.progress(1.0, text="Batch finished")
        message = (f"Batch finished: {len(outcome['succeeded'])} succeeded, "
                   f"{len(outcome['failed'])} failed.")
        if outcome["stopped"]:
            message += f" The batch was stopped early: {outcome['stopped']}"
        st.session_state["batch_message"] = message
        st.rerun()

    if st.session_state["batch_message"]:
        st.info(st.session_state["batch_message"])

    st.progress(len(done_ids) / total, text=f"{len(done_ids)} of {total} papers classified successfully")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total papers", total)
    m2.metric("Successful", len(done_ids))
    m3.metric("Failed (will be retried)", len(failed_ids))
    m4.metric("Not processed yet", total - len(done_ids) - len(failed_ids))
    st.caption(f"{batches_needed} batches of {BATCH_SIZE} are needed for {total} papers. "
               "Failed papers are retried first in the next batch.")

    if failed_ids:
        failed_table = pd.DataFrame({
            "paper_id": failed_ids,
            "error": [errors[p]["message"] for p in failed_ids],
            "attempts": [errors[p]["attempts"] for p in failed_ids],
        })
        with st.expander(f"Failed papers ({len(failed_ids)})", expanded=True):
            st.dataframe(failed_table)

    check = validate_all_results(df, records, sigs, taxonomy)
    if not check:
        st.success(f"Complete: all {total} papers are classified and passed validation "
                   f"(1-{MAX_TAGS} valid tags and exactly {SUMMARY_WORDS}-word summaries).")
    elif done_ids:
        st.warning(f"Not complete yet: {len(check)} of {total} papers still need to be classified.")

    with st.expander("Reset all results (start over)"):
        sure = st.checkbox("I understand this deletes all saved results")
        if st.button("Reset results", disabled=not sure):
            records.clear()
            errors.clear()
            save_progress(records, errors)
            st.session_state["batch_message"] = None
            st.session_state["survey"] = None
            st.rerun()

    # ---- 4. Results ------------------------------------------------------------
    st.header("4. Tagged papers")
    results = build_results_df(df, records, sigs)
    if results.empty:
        st.info("No papers have been classified yet. Click the batch button above.")
        st.stop()

    all_tags = sorted({t for tl in results["tag_list"] for t in tl})
    f1, f2 = st.columns(2)
    chosen_tags = f1.multiselect("Filter by topic", all_tags)
    chosen_years = f2.multiselect("Filter by year", sorted(results["year"].unique()))
    shown = filter_results(results, chosen_tags, chosen_years)
    st.write(f"Showing {len(shown)} of {len(results)} classified papers.")
    if shown.empty:
        st.info("No papers match these filters.")
    else:
        st.dataframe(shown[["paper_id", "title", "year", "venue", "tags", "summary"]])

    st.subheader("Topic trend (papers per year)")
    trend = tag_trend(shown)
    if trend.empty:
        st.info("Nothing to chart for the current filters.")
    else:
        st.line_chart(trend)

    download = results[REQUIRED_COLUMNS + ["tags", "summary", "summary_word_count"]]
    st.download_button("Download tagged results (CSV)", download.to_csv(index=False).encode("utf-8"),
                       file_name="tagged_papers.csv", mime="text/csv")

    # ---- 5. Literature survey --------------------------------------------------
    st.header("5. Literature survey")
    topic = st.selectbox("Choose a topic", all_tags)
    if st.button("Generate literature survey", disabled=not api_key):
        papers = select_survey_papers(results, topic)
        try:
            with st.spinner("Writing the survey..."):
                text = generate_survey(make_client(api_key), topic, papers, list(df["paper_id"]))
            st.session_state["survey"] = {"topic": topic, "text": text, "ids": list(papers["paper_id"])}
        except (PermanentAPIError, TemporaryAPIError, InvalidOutputError) as error:
            st.session_state["survey"] = None
            st.error(f"Could not create a valid survey: {error}")
        except Exception as error:  # noqa: BLE001
            st.session_state["survey"] = None
            st.error(f"Unexpected error: {type(error).__name__}: {str(error)[:200]}")

    survey = st.session_state["survey"]
    if survey:
        st.subheader(f"Survey: {survey['topic']}")
        st.write(survey["text"])
        st.caption("All cited IDs were checked against the uploaded CSV. "
                   f"Papers given to the model: {', '.join(survey['ids'])}")


if __name__ == "__main__":
    main()
