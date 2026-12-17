"""Start the web server:  python run.py   then open http://127.0.0.1:8000"""
import uvicorn

if __name__ == "__main__":
    # reload=True restarts the server whenever you save a .py file.
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
