# Food Group Classifier API

This project predicts the food group from nutrition values per 100 g.
It also shows 5 similar foods from the dataset.
I trained a Random Forest model, deployed it with FastAPI and Docker, added a Streamlit frontend and tracked the experiments with MLflow.

## Dataset

USDA FoodData Central, SR Legacy (April 2018, CSV):
https://fdc.nal.usda.gov/download-datasets

I used 10 nutrients: calories, protein, fat, carbs, sugar, fiber, sodium, saturated fat, cholesterol and water.
I joined 28 USDA categories into 9 groups. After cleaning there are 6464 foods.

## Model

Random Forest with 300 trees and balanced class weights.

Results on the test set:
Accuracy 0.919, Macro F1 0.882.
The best group is Meat (F1 0.97), the worst group is Fish & Seafood (F1 0.77).

For similar foods I used kNN with cosine distance on scaled features.

## Project structure

    main.py                  FastAPI app
    app.py                   Streamlit frontend
    train.py                 trains the model, logs it to MLflow and saves the files
    model.ipynb              data exploration and training step by step
    model.joblib             trained model
    knn.joblib               search for similar foods
    foods.csv                food table for the search
    requirements.txt         Python libraries for the API
    Dockerfile               container instructions
    .streamlit/config.toml   light theme for the Streamlit app

## How to run

Install the libraries:

    pip install -r requirements.txt
    pip install mlflow streamlit requests

Train the model (the dataset folder must be in the project folder).
The number is n_estimators, the default is 300:

    python train.py 300

Run the API locally:

    uvicorn main:app

Open http://127.0.0.1:8000/docs to test the API.

Run the API with Docker:

    docker build -t food-api .
    docker run -p 8000:8000 food-api

## Endpoints

GET / returns a message that the API is running.

POST /predict gets 10 nutrition values and returns the food group, the probability for every group and 5 similar foods.

## Frontend

The frontend is a Streamlit app (app.py). It sends the values to the FastAPI /predict endpoint and shows:

    the food group with a cartoon picture and the confidence
    the probability for all 9 groups as bars
    5 similar foods from the dataset

The user can pick an example food or move 10 sliders. The answer updates after every change.
The page also warns the user if protein, fat, carbs and water together are more than 100 g.

To run it, start the API in one terminal and Streamlit in another:

    uvicorn main:app
    streamlit run app.py

Then open http://localhost:8501.

## MLflow

Experiment tracking:
I created the experiment food-group-classifier. For every training run I log:

    parameters: model_type, n_estimators, class_weight, test_size
    metrics: accuracy, macro_f1
    artifacts: model.joblib and the MLflow model

Model Registry:
The model is registered as food-group-classifier. Every training run makes a new version.
I trained 3 versions with n_estimators 50, 100 and 300:

    n_estimators 50:  accuracy 0.912, macro F1 0.871
    n_estimators 100: accuracy 0.918, macro F1 0.881
    n_estimators 300: accuracy 0.919, macro F1 0.882

More trees give a better result, but after 100 trees the difference is very small.

MLflow 3.18 checks the saved model with skops. I trained the model myself, so in log_model I trust the type sklearn.tree._tree.Tree with skops_trusted_types.

MLflow saves the runs in the local file mlflow.db. To open the MLflow UI:

    mlflow ui --backend-store-uri sqlite:///mlflow.db

Then open http://127.0.0.1:5000.

## Limitations

The API does not check if the values are realistic. For example, it accepts 100 g of sugar and 33 g of fat in 100 g of food. The frontend shows a warning, but the API still answers.
The dataset is from the USA, so some local foods can be missing.
MLflow runs only locally, so the experiments are not shared online.