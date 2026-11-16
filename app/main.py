import uuid, threading, time
import gradio as gr
from fastapi import FastAPI
from gradio.routes import mount_gradio_app
from app.api.server import app as api_app
from app.agent.graph import ask
from app.pipeline.ingest import ingest_file, ingest_url
from app.pipeline.opensearch_store import delete_session, cleanup_expired_sessions

def _reaper_thread():
    while True:
        try:
            time.sleep(900)  # Every 15 minutes
            cleanup_expired_sessions(max_age_seconds=3600)  # Expire after 1 hour
        except Exception:
            pass

threading.Thread(target=_reaper_thread, daemon=True).start()

def upload_docs(files, session_id):
    if not files:
        return "Choose at least one file."
    results = []
    for file_path in files:
        try:
            results.append(ingest_file(file_path, session_id=session_id))
        except Exception as e:
            results.append({"file": str(file_path), "error": str(e)})
    return str(results)

def add_source(url, kind, session_id):
    try:
        return str(ingest_url(url, kind, tags=["external", "gradio"], session_id=session_id))
    except Exception as e:
        return f"Ingestion failed: {type(e).__name__}: {e}"

def chat(message, history, session_id):
    try:
        result = ask(message, session_id=session_id)
        answer = result.get("answer", "No answer")
        cites = result.get("citations", [])
        if cites:
            answer += "\n\n### Sources\n" + "\n".join(
                f"- **{c.get('title')}** (page {c.get('page')}) — {c.get('source_url')}\n  > {c.get('excerpt','')}\n  > Chunk: `{c.get('chunk_id')}`"
                for c in cites
            )
        return answer
    except Exception as e:
        return f"Error: {type(e).__name__}: {e}"

def reset_session(session_id):
    deleted = delete_session(session_id)
    new_session_id = str(uuid.uuid4())
    status_msg = f"✅ Session reset! Deleted {deleted} chunks from the vector database. A fresh private session has been started."
    return new_session_id, status_msg, []

with gr.Blocks(title="Enterprise Documentation Assistant") as demo:
    session_id = gr.State(lambda: str(uuid.uuid4()))
    
    with gr.Row():
        with gr.Column(scale=8):
            gr.Markdown("# 🏢 Enterprise Documentation Q&A Assistant\n*Upload documents or external URLs for your private session, then ask evidence-grounded questions.*")
        with gr.Column(scale=2, min_width=180):
            reset_btn = gr.Button("🗑️ Clear / End Session", variant="stop")
            session_status = gr.Markdown("*Private session active*")

    with gr.Tab("Ask"):
        chatbot_ui = gr.ChatInterface(
            fn=chat,
            additional_inputs=[session_id],
            title="Documentation Assistant",
            description="Answers are strictly grounded in documents uploaded during this session.",
        )

    with gr.Tab("Upload documents"):
        files = gr.File(
            file_count="multiple",
            file_types=[".pdf", ".txt", ".md", ".markdown", ".html", ".htm"],
            label="PDF / TXT / Markdown / HTML (Private to your session)"
        )
        upload_btn = gr.Button("Upload and Index for this Session", variant="primary")
        upload_out = gr.Textbox(label="Ingestion Result", lines=6)
        upload_btn.click(upload_docs, inputs=[files, session_id], outputs=upload_out)

    with gr.Tab("External sources"):
        url = gr.Textbox(label="Source URL", placeholder="https://docs.example.com/article")
        kind = gr.Dropdown(["web", "pdf", "rss", "sitemap", "api"], value="web", label="Source type")
        source_btn = gr.Button("Fetch, Store and Index for this Session", variant="primary")
        source_out = gr.Textbox(label="Ingestion Result", lines=6)
        source_btn.click(add_source, inputs=[url, kind, session_id], outputs=source_out)

    reset_btn.click(
        fn=reset_session,
        inputs=[session_id],
        outputs=[session_id, session_status, chatbot_ui.chatbot]
    )

    gr.Markdown("--- \n### 🔒 Session Privacy: Your documents and chunks are isolated to this session and completely wiped when you end the session.")

app = mount_gradio_app(api_app, demo, path="/")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=False)
