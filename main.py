import joblib
import pandas as pd
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

# I load the saved files once, when the API starts.
model = joblib.load("model.joblib")
knn = joblib.load("knn.joblib")
foods = pd.read_csv("foods.csv")

FEATURES = ["calories", "protein", "fat", "carbs", "sugar",
            "fiber", "sodium", "sat_fat", "cholesterol", "water"]

app = FastAPI(title="Food Group Classifier")


# This class describes the input data. All values are for 100 g of food.
class Food(BaseModel):
    calories: float
    protein: float
    fat: float
    carbs: float
    sugar: float
    fiber: float
    sodium: float
    sat_fat: float
    cholesterol: float
    water: float

    # This example is shown in Swagger, so it is easy to test.
    model_config = {
        "json_schema_extra": {
            "example": {
                "calories": 402, "protein": 25, "fat": 33, "carbs": 1.3, "sugar": 0.5,
                "fiber": 0, "sodium": 620, "sat_fat": 21, "cholesterol": 105, "water": 37,
            }
        }
    }


@app.get("/")
def root():
    return {"message": "ML API is running"}


@app.post("/predict")
def predict(item: Food):
    # I make a table with one row in the same column order as in training.
    x = pd.DataFrame([item.model_dump()])[FEATURES]

    # I get the group and the probability for every group.
    group = model.predict(x)[0]
    probs = model.predict_proba(x)[0]
    probabilities = {str(g): round(float(p), 3) for g, p in zip(model.classes_, probs)}

    # I find 5 similar foods with kNN.
    scaled = knn[0].transform(x)
    distances, indexes = knn[-1].kneighbors(scaled)
    similar = foods.iloc[indexes[0]][["description", "group"]].to_dict(orient="records")

    return {
        "group": str(group),
        "probabilities": probabilities,
        "similar_foods": similar,
    }


# I show the frontend page.
@app.get("/ui")
def ui():
    return FileResponse("static/index.html")