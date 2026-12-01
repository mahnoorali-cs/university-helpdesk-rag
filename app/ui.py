import requests
import streamlit as st

API = "http://127.0.0.1:8000"

st.set_page_config(page_title="University Helpdesk", page_icon="🎓")

# ---------- persistent state (survives reruns) ----------
if "messages" not in st.session_state:
    st.session_state.messages = []        # what we display
if "session_id" not in st.session_state:
    st.session_state.session_id = None    # assigned by the backend on the first question


# ---------- talking to the backend ----------
def api(method: str, path: str, **kwargs):
    """Call the backend. Returns (data, error_message); one of them is None."""
    try:
        r = requests.request(method, f"{API}{path}", timeout=120, **kwargs)
    except requests.exceptions.RequestException:
        return None, ("Cannot reach the backend. Is it running? "
                      "(uvicorn main:app --app-dir app)")
    if r.ok:
        return r.json(), None
    try:
        detail = r.json().get("detail", r.text)
    except ValueError:
        detail = r.text
    return None, f"Error {r.status_code}: {detail}"


def render_message(m: dict, show_debug: bool) -> None:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("sources"):
            with st.expander("Sources"):
                for s in m["sources"]:
                    st.write(f"[{s['n']}] {s['source']}, page {s['page']}")
        if show_debug and m.get("debug"):
            st.caption(m["debug"])


# ---------- sidebar ----------
with st.sidebar:
    st.header("Documents")

    # 1. Upload first, so the list below is already up to date in this run
    uploaded = st.file_uploader("Add PDF documents", type="pdf",
                                accept_multiple_files=True)
    if st.button("Index uploaded files", disabled=not uploaded):
        for f in uploaded:
            with st.spinner(f"Indexing {f.name}..."):
                result, err = api("POST", "/upload",
                                  files={"file": (f.name, f.getvalue(), "application/pdf")})
            if err:
                st.error(f"{f.name}: {err}")
            else:
                st.success(f"{f.name}: {result['pages']} pages, {result['chunks']} chunks")

    # 2. List what is indexed
    docs, err = api("GET", "/documents")
    names = []
    if err:
        st.error(err)
    elif not docs["documents"]:
        st.info("No documents indexed yet.")
    else:
        names = [d["filename"] for d in docs["documents"]]
        for d in docs["documents"]:
            st.write(f"📄 {d['filename']} ({d['chunks']} chunks)")

    # 3. Remove a document
    if names:
        with st.expander("Remove a document"):
            to_delete = st.selectbox("Choose a file", names)
            if st.button("Delete selected file"):
                _, err = api("DELETE", f"/documents/{to_delete}")
                if err:
                    st.error(err)
                else:
                    st.rerun()

    st.divider()
    show_debug = st.checkbox("Show debug info", value=False)
    if st.button("🗑 New chat"):
        if st.session_state.session_id:
            api("DELETE", f"/sessions/{st.session_state.session_id}")
        st.session_state.session_id = None
        st.session_state.messages = []
        st.rerun()


# ---------- main chat area ----------
st.title("🎓 University Helpdesk Assistant")
st.caption("Answers come only from the uploaded university documents.")

for m in st.session_state.messages:
    render_message(m, show_debug)

question = st.chat_input("Ask about attendance, exams, admission, fees...")
if question:
    user_msg = {"role": "user", "content": question}
    st.session_state.messages.append(user_msg)
    render_message(user_msg, show_debug)

    with st.spinner("Searching the documents..."):
        data, err = api("POST", "/chat", json={
            "question": question,
            "session_id": st.session_state.session_id,
        })

    if err:
        reply = {"role": "assistant", "content": f"⚠️ {err}"}
    else:
        st.session_state.session_id = data["session_id"]
        debug = f"reason: {data['reason']} | best score: {data['best_score']:.3f}"
        if data["standalone_question"] != question:
            debug += f" | searched as: {data['standalone_question']}"
        reply = {"role": "assistant", "content": data["answer"],
                 "sources": data["sources"], "debug": debug}

    st.session_state.messages.append(reply)
    render_message(reply, show_debug)