import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

# Generate dataset
n = 2000 # Increased size for better training
start_date = datetime(2024, 1, 1) # Arbitrary start date

data = []

for _ in range(n):
    # --- 1. RANDOM TIMESTAMP GENERATION ---
    # Pick a random day within a 30-day window
    random_day = random.randint(0, 30)
    # Pick a random second in the day (0 to 86400)
    random_second = random.randint(0, 86400)
    
    current_time = start_date + timedelta(days=random_day, seconds=random_second)
    
    # Extract features strictly available to your sensors
    day_of_week = current_time.weekday() # 0=Monday ... 6=Sunday
    hour_of_day = current_time.hour
    
    # --- 2. SIMULATE SENSOR DATA BASED ON TIME ---
    
    # Distance (Simulated GPS calculation)
    distance_km = np.random.uniform(0.5, 15.0)
    
    # Speed (Simulated Neo-6M GPS)
    # Logic: Rush hour (8-9am and 5-7pm) on WEEKDAYS (0-4) = Slow traffic
    is_weekend = day_of_week >= 5
    is_rush_hour = (8 <= hour_of_day <= 9) or (17 <= hour_of_day <= 19)
    
    if is_rush_hour and not is_weekend:
        speed_kmh = np.random.uniform(10, 25) # High traffic
    elif is_weekend:
         speed_kmh = np.random.uniform(40, 60) # Free flow
    else:
        speed_kmh = np.random.uniform(30, 50) # Normal traffic

    # Temperature (Simulated Temp Sensor)
    # Logic: Day is hotter than night
    if 10 <= hour_of_day <= 16:
        temperature = np.random.uniform(25, 35)
    else:
        temperature = np.random.uniform(15, 24)

    # Passenger Counting (Simulated Ultrasonic)
    # Logic: More people getting on/off during rush hour
    if is_rush_hour:
        people_moving = np.random.randint(2, 10)
    else:
        people_moving = np.random.randint(0, 3)
        
    # Occupancy (Simulated Calculated state)
    current_occupancy = np.random.randint(0, 50)

    # --- 3. TARGET CALCULATION (ETA) ---
    dwell_time_sec = people_moving * 5 + np.random.randint(5, 15)
    
    # Physics: Time = Distance / Speed
    travel_time_hours = distance_km / speed_kmh
    travel_time_min = (travel_time_hours * 60) + (dwell_time_sec / 60)
    
    # Add noise (Reality factor)
    noise = np.random.normal(0, 1.5) 
    final_eta = max(1, travel_time_min + noise)

    data.append([
        day_of_week, 
        hour_of_day, 
        round(distance_km, 2), 
        round(speed_kmh, 1), 
        round(temperature, 1), 
        people_moving, 
        current_occupancy, 
        round(final_eta, 1)
    ])

# Create DataFrame
columns = [
    "day_of_week", 
    "hour_of_day", 
    "distance_remaining_km", 
    "current_speed_kmh", 
    "temperature_c", 
    "people_moving", 
    "current_occupancy", 
    "eta_min"
]

df = pd.DataFrame(data, columns=columns)

# Verify the spread of days
print("Count of data points per day of week (0=Mon, 6=Sun):")
print(df['day_of_week'].value_counts().sort_index())

file_path = "./smart_bus_dataset_randomized.csv"
df.to_csv(file_path, index=False)
print(f"Saved to {file_path}")