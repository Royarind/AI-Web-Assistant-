# config.py
# Central registry for all available task modules and their keywords

AVAILABLE_TASK_MODULES = {
    "travel_planning": {
        "module": "travel_planning",
        "class": "TravelPlanning",
        "keywords": ["travel", "trip", "vacation", "plan", "itinerary"],
        "description": "Plan your travel itinerary, including flights and destinations."
    },
    "hotel_booking": {
        "module": "hotel_booking",
        "class": "HotelBooking",
        "keywords": ["hotel", "room", "stay", "accommodation", "booking"],
        "description": "Book hotels and manage your accommodation needs."
    }
    # Add more modules here as needed
}
