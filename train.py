import glob
import os
import sys

import joblib
import mlflow
import mlflow.sklearn
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split
from sklearn.neighbors import NearestNeighbors
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

# I can set the number of trees from the terminal, for example: python train.py 100
N_ESTIMATORS = int(sys.argv[1]) if len(sys.argv) > 1 else 300

found = glob.glob("FoodData*/**/food.csv", recursive=True)
DATA_DIR = os.path.dirname(found[0])

NUTRIENTS = {
    1008: "calories", 1003: "protein", 1004: "fat", 1005: "carbs",
    2000: "sugar", 1079: "fiber", 1093: "sodium", 1258: "sat_fat",
    1253: "cholesterol", 1051: "water",
}
FEATURES = list(NUTRIENTS.values())

GROUPS = {
    1: "Dairy & Eggs",
    5: "Meat", 7: "Meat", 10: "Meat", 13: "Meat", 17: "Meat",
    15: "Fish & Seafood",
    11: "Vegetables & Legumes", 16: "Vegetables & Legumes",
    9: "Fruits",
    8: "Grains & Baked", 18: "Grains & Baked", 20: "Grains & Baked",
    19: "Sweets & Snacks", 23: "Sweets & Snacks",
    4: "Fats, Nuts & Seeds", 12: "Fats, Nuts & Seeds",
    14: "Beverages",
}

# I load the tables.
food = pd.read_csv(f"{DATA_DIR}/food.csv")
food_nutrient = pd.read_csv(f"{DATA_DIR}/food_nutrient.csv", usecols=["fdc_id", "nutrient_id", "amount"])

# I make a wide table: one row is one food.
food_nutrient = food_nutrient[food_nutrient["nutrient_id"].isin(NUTRIENTS)]
wide = food_nutrient.pivot_table(index="fdc_id", columns="nutrient_id", values="amount")
wide = wide.rename(columns=NUTRIENTS).reset_index()

# I add the groups and fill the missing values with 0.
food["group"] = food["food_category_id"].map(GROUPS)
df = food.dropna(subset=["group"]).merge(wide, on="fdc_id")
df[FEATURES] = df[FEATURES].fillna(0)
print("Number of foods:", len(df))

# I split the data.
X = df[FEATURES]
y = df["group"]
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)

# I save all experiments in a local database file mlflow.db.
mlflow.set_tracking_uri("sqlite:///mlflow.db")
mlflow.set_experiment("food-group-classifier")

with mlflow.start_run():
    model = RandomForestClassifier(n_estimators=N_ESTIMATORS, class_weight="balanced", random_state=42)
    model.fit(X_train, y_train)

    pred = model.predict(X_test)
    accuracy = accuracy_score(y_test, pred)
    macro_f1 = f1_score(y_test, pred, average="macro")
    print("n_estimators:", N_ESTIMATORS)
    print("Accuracy:", round(accuracy, 3))
    print("Macro F1:", round(macro_f1, 3))
    print(classification_report(y_test, pred))

    # I log the parameters of the model.
    mlflow.log_param("model_type", "RandomForestClassifier")
    mlflow.log_param("n_estimators", N_ESTIMATORS)
    mlflow.log_param("class_weight", "balanced")
    mlflow.log_param("test_size", 0.2)

    # I log the metrics.
    mlflow.log_metric("accuracy", accuracy)
    mlflow.log_metric("macro_f1", macro_f1)

    # I save the model file and log it as an artifact.
    joblib.dump(model, "model.joblib", compress=3)
    mlflow.log_artifact("model.joblib")

    # I log the model and register it in the Model Registry.
    # MLflow checks the saved model with skops. I trained this model myself, so I trust the tree type.
    mlflow.sklearn.log_model(
        model,
        name="model",
        registered_model_name="food-group-classifier",
        skops_trusted_types=["sklearn.tree._tree.Tree"],
    )

# I build the search for similar foods and save the files for the API.
knn = make_pipeline(StandardScaler(), NearestNeighbors(n_neighbors=5, metric="cosine"))
knn.fit(df[FEATURES])
joblib.dump(knn, "knn.joblib")
df[["description", "group"] + FEATURES].reset_index(drop=True).to_csv("foods.csv", index=False)
print("Saved: model.joblib, knn.joblib, foods.csv")
