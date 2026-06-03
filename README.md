- Change directory to `backend`
- Run `uvicorn app.main:app --reload` to run the backend
- In terminal 2 change directory to `backend`
- Run `celery -A app.worker.worker:celery_app worker --loglevel=info` to run the celery


## To upload a doc and observe it's status:
- upload: `curl -X POST http://localhost:8000/api/v1/documents/upload -F "file=@./docs/<doc>"`
- observe status: `curl -N http://localhost:8000/api/v1/documents/<doc_id>/events`