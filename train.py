import glob
import os

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split
from sklearn.neighbors import NearestNeighbors
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

# I find the folder with the data.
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

# I split the data and train the model.
X = df[FEATURES]
y = df["group"]
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)

model = RandomForestClassifier(n_estimators=300, class_weight="balanced", random_state=42)
model.fit(X_train, y_train)

# I check the model.
pred = model.predict(X_test)
print("Accuracy:", round(accuracy_score(y_test, pred), 3))
print("Macro F1:", round(f1_score(y_test, pred, average="macro"), 3))
print(classification_report(y_test, pred))

# I build the search for similar foods.
knn = make_pipeline(StandardScaler(), NearestNeighbors(n_neighbors=5, metric="cosine"))
knn.fit(df[FEATURES])

# I save the files for the API.
joblib.dump(model, "model.joblib", compress=3)
joblib.dump(knn, "knn.joblib")
df[["description", "group"] + FEATURES].reset_index(drop=True).to_csv("foods.csv", index=False)
print("Saved: model.joblib, knn.joblib, foods.csv")