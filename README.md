# Food Group Classifier API

This project predicts the food group from nutrition values per 100 g.
It also shows 5 similar foods from the dataset.
I trained a Random Forest model and deployed it with FastAPI and Docker.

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

    main.py            FastAPI app
    train.py           trains and saves the model
    model.ipynb        data exploration and training step by step
    model.joblib       trained model
    knn.joblib         search for similar foods
    foods.csv          food table for the search
    requirements.txt   Python libraries
    Dockerfile         container instructions

## How to run

Train the model (the dataset folder must be in the project folder):

    python train.py

Run the API locally:

    pip install -r requirements.txt
    uvicorn main:app

Run with Docker:

    docker build -t food-api .
    docker run -p 8000:8000 food-api

Open http://127.0.0.1:8000/docs to test the API.

## Endpoints

GET / returns a message that the API is running.

POST /predict gets 10 nutrition values and returns the food group, the probability for every group and 5 similar foods.

## Limitations

The API does not check if the values are realistic. For example, it accepts 100 g of sugar and 33 g of fat in 100 g of food.
The dataset is from the USA, so some local foods can be missing.