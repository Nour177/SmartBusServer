import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
import joblib

# 1. Load the dataset you just generated
df = pd.read_csv("smart_bus_dataset_randomized.csv")

# 2. Separate Features (Inputs) and Target (Output)
# X = The data from your sensors
# y = The answer (ETA)
X = df.drop("eta_min", axis=1)
y = df["eta_min"]

# 3. Split into Training (80%) and Testing (20%) data
# We hide 20% of the data to test the model later to see if it's accurate
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# 4. Initialize and Train the Model
# n_estimators=100 means we use 100 "decision trees" to vote on the answer
model = RandomForestRegressor(n_estimators=100, random_state=42)
print("Training model... this might take a second...")
model.fit(X_train, y_train)

# 5. Evaluate the Model
predictions = model.predict(X_test)
mae = mean_absolute_error(y_test, predictions)

print("------------------------------------------------")
print(f"Model Trained Successfully!")
print(f"Average Error: +/- {mae:.2f} minutes") 
# If MAE is 1.5, it means the prediction is usually within 1.5 mins of reality.
print("------------------------------------------------")

# 6. Save the trained model
# This creates a file in the model directory
import os
model_path = os.path.join(os.path.dirname(__file__), "bus_eta_model.pkl")
joblib.dump(model, model_path)
print(f"Model saved as '{model_path}'")