# I use a small Python image. The version must be the same as on my computer
FROM python:3.12-slim

# I set the working folder inside the container
WORKDIR /app

# I install the libraries first. Docker caches this step, so the next builds are faster
COPY requirements.txt .
RUN pip install -r requirements.txt

# I copy only the files that the API needs. I do not copy the dataset and venv
COPY main.py model.joblib knn.joblib foods.csv ./

# I start the API. Host 0.0.0.0 makes it available from outside the container
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]