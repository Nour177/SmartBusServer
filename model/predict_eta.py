import joblib
import pandas as pd

# 1. Load the trained model (The "Brain")
model = joblib.load("bus_eta_model.pkl")

# --- SIMULATING LIVE SENSOR DATA ---
# In your real project, replace these variables with real `sensor.read()` values.

# Example: It's Monday (0), 5:00 PM (17), Bus is 4.5km away, 
# Traffic is heavy (15km/h), It's hot (30C), 5 people moving, Occupancy 20.
current_sensor_data = {
    "day_of_week": 0,             # Monday
    "hour_of_day": 17,            # 5 PM
    "distance_remaining_km": 4.5, # Calculated from GPS Lat/Lon
    "current_speed_kmh": 15.0,    # From GPS Speed
    "temperature_c": 30.0,        # From Temp Sensor
    "people_moving": 5,           # From Ultrasonic
    "current_occupancy": 20       # Calculated
}

# 2. Prepare the data for the model
# We must convert the dictionary to a DataFrame (table) with 1 row
input_df = pd.DataFrame([current_sensor_data])
print(input_df.head())

# 3. Ask the model for the ETA
predicted_eta = model.predict(input_df)

print("-----------------------------")
print(f"LIVE SENSOR INPUTS: {current_sensor_data}")
print(f"PREDICTED ARRIVAL: {predicted_eta[0]:.2f} minutes")
print("-----------------------------")