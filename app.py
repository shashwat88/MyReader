import types
import streamlit as st
import streamlit.components.v1 as components
from streamlit_js_eval import streamlit_js_eval
from google import genai
from google.genai.types import Content, Part


st.set_page_config(page_title="My Reading Companion", page_icon="🤖")
st.title("My Reading Companion")

# initialize app state
if "upload_complete" not in st.session_state:
    st.session_state["upload_complete"] = False
if "uploaded_file" not in st.session_state:
    st.session_state["uploaded_file"] = None
if "upload_counter" not in st.session_state:
    st.session_state.upload_counter = 0
if "messages" not in st.session_state:
    st.session_state["messages"] = []
if "chat_completed" not in st.session_state:
    st.session_state["chat_completed"] = False
if "chat_started" not in st.session_state:
    st.session_state["chat_started"] = False
if "run_start_chat" not in st.session_state:
    st.session_state["run_start_chat"] = False

def upload_complete():
    st.session_state["upload_complete"] = True

def reset_upload():
    # Reset state and change counter so uploader widget gets a new key
    st.session_state["upload_complete"] = False
    st.session_state["uploaded_file"] = None
    st.session_state["upload_counter"] += 1
    # Force a rerun by toggling a query param if available (works across Streamlit versions)
    try:
        st.query_params = {"upload_reset": st.session_state["upload_counter"]}
    except Exception:
        # If the function isn't available, rely on the normal Streamlit rerun triggered by the button click
        pass
if not st.session_state["chat_started"]:
    # Use a counter so each uploader instance has a unique key (allows clearing)
    uploader_key = f"uploader_{st.session_state['upload_counter']}"

    # Always render the uploader (its key changes when resetting)
    st.file_uploader(
        "Upload a file (PDF, DOCX, or TXT)",
        type=["pdf", "docx", "txt"],
        key=uploader_key,
        on_change=upload_complete,
    )


    if not st.session_state["upload_complete"]:
        st.info("Please upload a file to get started.")
        # show a hint if the widget already has a selection
        if st.session_state.get(uploader_key) is not None:
            st.warning("File selected. It will be processed once uploaded.")
    else:
        # copy the file from the widget key into our non-widget storage key (safe to assign)
        if st.session_state.get("uploaded_file") is None:
            st.session_state["uploaded_file"] = st.session_state.get(uploader_key)

        if st.session_state["uploaded_file"] is not None:
            st.success("File uploaded successfully!")
        else:
            st.error("File upload failed. Please try again!")

        if st.button("Upload new file"):
            reset_upload()

        if st.button("Start Chatting", on_click=lambda: st.session_state.update({"chat_started": True})):
            if st.session_state.get("uploaded_file") is None:
                st.warning("Please upload a file before starting chat.")
           

if st.session_state.upload_complete and not st.session_state.chat_completed:
    # The messages key stores the entire history of our chat, including all messages sent by the user and the assistant.
    # It acts as a container that keeps track of the conversation as it evolves.

    client = genai.Client()
    # client = OpenAI(api_key=st.secrets["OPENAI_API_KEY"])

    if "llm" not in st.session_state:
        st.session_state["llm"] = "gemini-3-flash-preview"

    if not st.session_state.messages:
        st.session_state.messages = [{"role": "system", "content": f"You are a helpful teacher who has expertise in the subject and can answer questions from the book {st.session_state['uploaded_file']}. Answer the questions relevent to the book and subject and if you do not find the answer in the book let the user know gracefully. If the answer to the question is not found in the book, then answer the question from the internet."}]

    for message in st.session_state.messages:
        if message["role"] != "system":
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
    
    if prompt := st.chat_input("Your answer here:", max_chars=200):
            st.session_state.messages.append({"role": "user", "content": prompt})

            with st.chat_message("user"):
                st.markdown(prompt)

            with st.chat_message("assistant"):
                contents = [
                    Content(
                        role=m["role"],
                        parts=[Part(text=m["content"])]
                    )
                    for m in st.session_state.messages
                ]

                stream = client.models.generate_content_stream(
                    model=st.session_state["llm"],
                    contents=contents
                )
                full_response = ""
                for chunk in stream:
                        # Each chunk contains candidates → content → parts → text
                    if chunk.candidates:
                        for part in chunk.candidates[0].content.parts:
                            if hasattr(part, "text"):
                                full_response += part.text
                                st.write(part.text)  # stream to UI

            

            st.session_state.messages.append({"role": "assistant", "content": full_response})

        