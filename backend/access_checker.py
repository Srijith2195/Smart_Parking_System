import csv
from datetime import datetime

AUTHORIZED_PLATES_FILE = 'authorized_plates.csv'
LOG_FILE = 'logs.csv'

def check_access(plate_number):
    # Normalize plate number (remove spaces, uppercase)
    normalized_plate = plate_number.replace(" ", "").upper()

    # Load authorized plates
    with open(AUTHORIZED_PLATES_FILE, mode='r') as file:
        authorized_plates = [line.strip().replace(" ", "").upper() for line in file]

    # Check if plate is authorized
    access_granted = normalized_plate in authorized_plates

    # Log the attempt
    with open(LOG_FILE, mode='a', newline='') as file:
        writer = csv.writer(file)
        writer.writerow([plate_number, "Yes" if access_granted else "No", datetime.now().strftime('%Y-%m-%d %H:%M:%S')])

    return access_granted
