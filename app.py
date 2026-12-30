
import json
from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="AWS Certification Practice Test",
    page_icon="☁️",
    layout="wide",
)

# ---------- Styling ----------

st.markdown("""
<style>
    .stApp {
        background-color: #101820;
        color: #E5E7EB;
    }

    h1, h2, h3 {
        color: #55D6BE !important;
    }

    p, label, li {
        color: #E5E7EB;
    }

    .subtitle {
        color: #94A3B8;
        font-size: 14px;
        letter-spacing: 1px;
    }

    .question-card {
        background: #182630;
        border: 1px solid #28504F;
        border-radius: 16px;
        padding: 28px;
        margin: 22px 0;
        max-width: 100%;
        box-sizing: border-box;
        overflow-wrap: anywhere;
    }

    .question-card h2 {
        color: #55D6BE;
        margin-top: 0;
        font-size: 30px;
    }

    .question-card p {
        color: #E5E7EB;
        font-size: 20px;
        line-height: 1.6;
        margin-bottom: 0;
        overflow-wrap: anywhere;
        word-break: normal;
    }

    .feedback {
        padding: 18px 24px;
        border-radius: 12px;
        margin: 20px 0;
        font-size: 18px;
        font-weight: 700;
    }

    .feedback-correct {
        background: #123C3A;
        border: 1px solid #28756B;
        color: #55D6BE;
    }

    .feedback-incorrect {
        background: #3B2028;
        border: 1px solid #8F4653;
        color: #FF9AA9;
    }

    .explanation-panel {
        background: #182630;
        border: 1px solid #28504F;
        border-radius: 12px;
        padding: 20px 24px;
        margin: 12px 0 24px 0;
        color: #E5E7EB;
        font-size: 17px;
        line-height: 1.6;
    }

    .answer-panel {
        background: #182630;
        border: 1px solid #28504F;
        border-radius: 12px;
        padding: 16px 24px;
        margin: 12px 0;
        color: #E5E7EB;
        font-size: 17px;
        line-height: 1.6;
    }

    div.stButton > button {
        border-radius: 9px;
        border: 1px solid #55D6BE;
        background-color: #243944;
        color: #E5E7EB;
        padding: 10px 22px;
        font-weight: 600;
    }

    div.stButton > button:hover {
        border-color: #55D6BE;
        background-color: #28504F;
        color: white;
    }

    div.stButton > button:disabled {
        opacity: 0.4;
    }

    [data-testid="stRadio"] label,
    [data-testid="stCheckbox"] label {
        color: #E5E7EB !important;
    }

    [data-testid="stRadio"] p,
    [data-testid="stCheckbox"] p {
        color: #E5E7EB !important;
        font-size: 17px;
    }

    [data-testid="stMultiSelect"] > div {
        background-color: #182630;
    }

    [data-testid="stProgressBar"] > div > div {
        background-color: #55D6BE;
    }

    .stCaption {
        color: #94A3B8;
    }

    hr {
        border-color: #52616B;
    }
</style>
""", unsafe_allow_html=True)


# ---------- Load question bank ----------

@st.cache_data
def load_questions():
    path = Path(__file__).parent / "questions.json"

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


bank = load_questions()
questions = bank["questions"]
total = len(questions)


# ---------- Session state ----------

if "current" not in st.session_state:
    st.session_state.current = 0

# Original submitted answers: never overwritten by retries.
if "answers" not in st.session_state:
    st.session_state.answers = {}

if "draft_answers" not in st.session_state:
    st.session_state.draft_answers = {}

if "submitted" not in st.session_state:
    st.session_state.submitted = {}

# Latest checked retry answers, stored separately.
if "retry_answers" not in st.session_state:
    st.session_state.retry_answers = {}

if "finished" not in st.session_state:
    st.session_state.finished = False

if "question_slider" not in st.session_state:
    st.session_state.question_slider = 1


# ---------- Answer checking ----------

def answer_is_correct(question_id, given):
    question = next(
        q for q in questions if q["id"] == question_id
    )

    if given is None:
        return False

    correct = question["answer"]

    if isinstance(correct, list):
        return set(given) == set(correct)

    return given == correct


def is_correct(question_id):
    """Check the original submitted answer."""

    return answer_is_correct(
        question_id,
        st.session_state.answers.get(question_id)
    )


# ---------- Draft answer functions ----------

def save_radio_draft(question_id, widget_key):
    """Save a single-choice selection immediately."""

    value = st.session_state.get(widget_key)

    if value is not None:
        st.session_state.draft_answers[question_id] = value

    # A changed selection invalidates previous retry feedback.
    st.session_state.retry_answers.pop(question_id, None)


def save_checkbox_draft(question_id, option_keys):
    """Save all multiple-response selections immediately."""

    selected = []

    for key in option_keys:
        widget_key = f"check_{question_id}_{key}"

        if st.session_state.get(widget_key, False):
            selected.append(key)

    st.session_state.draft_answers[question_id] = selected

    # A changed selection invalidates previous retry feedback.
    st.session_state.retry_answers.pop(question_id, None)


# ---------- Other functions ----------

def show_warning(message):
    st.markdown(
        f"""
        <div style="
            background-color: #59451C;
            border: 1px solid #C69B42;
            border-radius: 10px;
            padding: 20px 24px;
            margin: 15px 0;
            color: #FFFFFF;
            font-size: 18px;
            font-weight: 600;
        ">
            {message}
        </div>
        """,
        unsafe_allow_html=True,
    )


def restart_test():
    st.session_state.current = 0
    st.session_state.question_slider = 1
    st.session_state.answers = {}
    st.session_state.draft_answers = {}
    st.session_state.submitted = {}
    st.session_state.retry_answers = {}
    st.session_state.finished = False

    for key in list(st.session_state.keys()):
        if key.startswith(("single_", "check_")):
            del st.session_state[key]


def sync_current_from_slider():
    st.session_state.current = (
        st.session_state.question_slider - 1
    )


def go_previous():
    st.session_state.current -= 1
    st.session_state.question_slider = (
        st.session_state.current + 1
    )


def go_next():
    st.session_state.current += 1
    st.session_state.question_slider = (
        st.session_state.current + 1
    )


def display_answer(question, answer):
    if answer is None:
        st.write("Not answered")
        return

    if isinstance(answer, list):
        lines = [
            f"{key}. {question['options'][key]}"
            for key in answer
        ]
    else:
        lines = [
            f"{answer}. {question['options'][answer]}"
        ]

    st.markdown(
        '<div class="answer-panel">'
        + "<br>".join(lines)
        + "</div>",
        unsafe_allow_html=True,
    )


def display_correct_answer(question):
    display_answer(question, question["answer"])


def display_feedback(correct):
    if correct:
        st.markdown(
            '<div class="feedback feedback-correct">Correct</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="feedback feedback-incorrect">Incorrect</div>',
            unsafe_allow_html=True,
        )


# ---------- Header ----------

st.title("Madel and James's AWS Certification Exam Practice Test")

st.markdown(
    '<p class="subtitle">UTILON ONE · AWS CERTIFIED CLOUD PRACTITIONER (CLF-C02)</p>',
    unsafe_allow_html=True,
)

st.markdown("---")


# ---------- Results screen ----------

if st.session_state.finished:

    correct_count = sum(
        1 for q in questions
        if q["id"] in st.session_state.submitted
        and is_correct(q["id"])
    )

    attempted = len(st.session_state.submitted)
    percentage = round((correct_count / total) * 100)

    st.header("Test results")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Score", f"{correct_count} / {total}")

    with col2:
        st.metric("Percentage", f"{percentage}%")

    with col3:
        st.metric("Attempted", f"{attempted} / {total}")

    st.progress(attempted / total)

    st.markdown("---")
    st.subheader("Review")

    for q in questions:
        qid = q["id"]

        submitted = qid in st.session_state.submitted
        original_correct = submitted and is_correct(qid)

        status = (
            "Correct"
            if original_correct
            else "Incorrect or unanswered"
        )

        with st.expander(f"Question {qid} — {status}"):

            st.write(q["question"])

            st.markdown(
                "**Correct! Your answer was:**"
                if original_correct
                else "**Your first submitted answer:**"
            )
            display_answer(
                q,
                st.session_state.answers.get(qid)
            )

            if not original_correct:
                st.markdown("**Correct answer:**")
                display_correct_answer(q)

            st.markdown(
                "**First attempt result:** "
                + (
                    "Correct"
                    if original_correct
                    else "Incorrect or unanswered"
                )
            )

            if qid in st.session_state.retry_answers:
                retry = st.session_state.retry_answers[qid]
                retry_correct = answer_is_correct(qid, retry)

                st.markdown("---")
                st.markdown("**Latest checked retry:**")
                display_answer(q, retry)

                st.markdown(
                    "**Retry result:** "
                    + ("Correct" if retry_correct else "Incorrect")
                )

            st.markdown("**Explanation:**")
            st.write(q["explanation"])

    if st.button("Restart test", type="primary"):
        restart_test()
        st.rerun()

    st.stop()


# ---------- Current question ----------

index = st.session_state.current
question = questions[index]
qid = question["id"]

answered = qid in st.session_state.submitted
correct_answer = question["answer"]


# ---------- Progress and slider ----------

st.progress((index + 1) / total)

st.slider(
    "Jump to question",
    min_value=1,
    max_value=total,
    value=index + 1,
    step=1,
    key="question_slider",
    on_change=sync_current_from_slider,
)

st.caption(f"Question {index + 1} of {total}")

domain_name = bank["domains"][str(question["domain"])]

st.caption(f"DOMAIN {question['domain']} · {domain_name}")


# ---------- Question card ----------

st.markdown(
    f"""
    <div class="question-card">
        <h2>Question {qid}</h2>
        <p>{question["question"]}</p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ---------- Answer selection ----------

is_multiple = question["type"] == "multiple_response"

selected = []

if is_multiple:

    required_count = len(correct_answer)
    option_keys = list(question["options"].keys())

    st.caption(f"Select {required_count} answers.")
    st.markdown("**Choose your answers**")

    for key, option_text in question["options"].items():

        widget_key = f"check_{qid}_{key}"

        if widget_key not in st.session_state:
            st.session_state[widget_key] = (
                key in st.session_state.draft_answers.get(qid, [])
            )

        checked = st.checkbox(
            f"{key}. {option_text}",
            key=widget_key,
            on_change=save_checkbox_draft,
            args=(qid, option_keys),
        )

        if checked:
            selected.append(key)

else:

    st.markdown("**Choose your answer**")

    option_keys = list(question["options"].keys())
    widget_key = f"single_{qid}"

    draft_value = st.session_state.draft_answers.get(qid)

    if draft_value is None and answered:
        draft_value = st.session_state.answers.get(qid)

    default_index = (
        option_keys.index(draft_value)
        if draft_value in option_keys
        else None
    )

    selected = st.radio(
        "Choose your answer",
        options=option_keys,
        format_func=lambda key: (
            f"{key}. {question['options'][key]}"
        ),
        index=default_index,
        key=widget_key,
        on_change=save_radio_draft,
        args=(qid, widget_key),
        label_visibility="collapsed",
    )


# ---------- Submit or retry ----------

if not answered:

    if st.button("Submit answer", type="primary"):

        if not selected:
            show_warning("Please select an answer first.")

        elif is_multiple and len(selected) != len(correct_answer):
            show_warning(
                f"Please select exactly {len(correct_answer)} answers."
            )

        else:
            submitted_answer = (
                sorted(selected) if is_multiple else selected
            )

            # Record the first answer permanently.
            st.session_state.answers[qid] = submitted_answer
            st.session_state.draft_answers[qid] = submitted_answer
            st.session_state.submitted[qid] = True

            st.rerun()

else:

    # Display the original result. A correct first answer needs only one answer panel.
    original_correct = is_correct(qid)
    st.markdown("**First attempt:**")
    display_feedback(original_correct)

    if original_correct:
        st.markdown("**Correct! Your answer was:**")
        display_answer(
            question,
            st.session_state.answers.get(qid)
        )
    else:
        st.markdown("**Your first submitted answer:**")
        display_answer(
            question,
            st.session_state.answers.get(qid)
        )

        st.markdown("**Correct answer:**")
        display_correct_answer(question)

    st.markdown("**Explanation**")

    st.markdown(
        f'<div class="explanation-panel">{question["explanation"]}</div>',
        unsafe_allow_html=True,
    )

    # Retries are available only when the original answer was incorrect.
    if not original_correct:
        if qid in st.session_state.retry_answers:
            st.markdown("---")
            st.markdown("**Latest retry result:**")

            retry_answer = st.session_state.retry_answers[qid]

            display_feedback(
                answer_is_correct(qid, retry_answer)
            )

            st.markdown("**Your latest checked answer:**")
            display_answer(question, retry_answer)

        st.markdown("---")
        st.markdown("**You can change your selection and try again.**")

        if st.button("Check revised answer", type="primary"):

            if not selected:
                show_warning("Please select an answer first.")

            elif is_multiple and len(selected) != len(correct_answer):
                show_warning(
                    f"Please select exactly {len(correct_answer)} answers."
                )

            else:
                retry_answer = (
                    sorted(selected) if is_multiple else selected
                )

                # Store retry separately. Never overwrite the first answer.
                st.session_state.retry_answers[qid] = retry_answer
                st.rerun()


# ---------- Navigation ----------

st.markdown("---")

previous_col, next_col = st.columns(2)

with previous_col:

    st.button(
        "← Previous",
        disabled=(index == 0),
        use_container_width=True,
        on_click=go_previous,
    )

with next_col:

    if index < total - 1:

        st.button(
            "Next →",
            use_container_width=True,
            on_click=go_next,
        )

    else:

        if st.button(
            "Finish test",
            type="primary",
            use_container_width=True,
        ):
            st.session_state.finished = True
            st.rerun()


# ---------- Running score ----------

correct_so_far = sum(
    1 for q in questions
    if q["id"] in st.session_state.submitted
    and is_correct(q["id"])
)

st.markdown("---")

st.caption(
    f"Correct answers so far: {correct_so_far} · "
    f"Submitted: {len(st.session_state.submitted)} / {total}"
)
