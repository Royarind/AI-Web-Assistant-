# travel_planning.py

import re
from datetime import datetime as dt

class TravelPlanning:
    def __init__(self, groq_client, **kwargs):
        self.groq_client = groq_client
        self.schema = {
            "origin":           "Where are you traveling from?",
            "destination":      "Which city/region are you travelling to?",
            "trip_type":        "Is this a one-way trip or return trip?",
            "departure_date":   "When do you want to depart? (dd/mm/yyyy format)",
            "return_date":      "When do you want to return? (dd/mm/yyyy format)",
            "transportation":   "How do you plan to get there? (plane, train, car, etc.)",
            "accommodation":    "Where do you plan to stay? (hotel, Airbnb, etc.)",
            "adults":           "Number of adults?",
            "children":         "Number of children?",
            "budget":           "What is your approximate budget in INR? (optional, say skip)"
        }
        self.validation_rules = {
            "origin": {
                "type": "city",
                "required": True,
                "min_length": 3,
                "examples": ["Mumbai", "Delhi", "Bangalore"],
                "error_msg": "Please provide a valid city name (e.g., Mumbai, Delhi, Chennai)"
            },
            "destination": {
                "type": "city",
                "required": True,
                "min_length": 3,
                "examples": ["Goa", "Paris", "Tokyo"],
                "error_msg": "Please provide a valid destination city (e.g., Goa, Paris, London)"
            },
            "trip_type": {
                "type": "choice",
                "required": True,
                "valid_options": ["one-way", "return", "round-trip", "oneway", "roundtrip"],
                "examples": ["one-way", "return", "round-trip"],
                "error_msg": "Please specify trip type: one-way or return"
            },
            "departure_date": {
                "type": "single_date",
                "required": True,
                "format": "dd/mm/yyyy",
                "examples": ["25/12/2024", "15/01/2025"],
                "error_msg": "Please provide departure date in dd/mm/yyyy format (e.g., 25/12/2024)"
            },
            "return_date": {
                "type": "single_date",
                "required": False,
                "format": "dd/mm/yyyy",
                "examples": ["30/12/2024", "20/01/2025"],
                "error_msg": "Please provide return date in dd/mm/yyyy format (e.g., 30/12/2024)"
            },
            "transportation": {
                "type": "choice",
                "required": True,
                "valid_options": ["plane", "train", "car", "bus", "bike", "flight", "airplane", "railway"],
                "examples": ["flight", "train", "car"],
                "error_msg": "Please specify transportation mode: plane/flight, train, car, or bus"
            },
            "accommodation": {
                "type": "choice",
                "required": True,
                "valid_options": ["hotel", "airbnb", "resort", "hostel", "guesthouse", "apartment", "villa", "friends", "family"],
                "examples": ["hotel", "Airbnb", "resort"],
                "error_msg": "Please specify accommodation: hotel, Airbnb, resort, or staying with friends/family"
            },
            "adults": {
                "type": "number",
                "required": True,
                "min": 1,
                "max": 50,
                "examples": ["1", "2", "4"],
                "error_msg": "Please provide number of adults (1-50)"
            },
            "children": {
                "type": "number",
                "required": True,
                "min": 0,
                "max": 20,
                "examples": ["0", "1", "2"],
                "error_msg": "Please provide number of children (0-20, or say 'none')"
            },
            "budget": {
                "type": "budget",
                "required": False,
                "min": 1000,
                "max": 10000000,
                "examples": ["15000", "50,000", "1,50,000", "skip"],
                "error_msg": "Please provide budget in INR (e.g., 15000, 50,000) or say 'skip'"
            }
        }

    def get_required_fields(self, collected):
        base_fields = ["origin", "destination", "trip_type", "departure_date", "transportation", "accommodation", "adults", "children"]
        trip_type = collected.get("trip_type", "").lower()
        if trip_type in ["return", "round-trip", "roundtrip"]:
            idx = base_fields.index("departure_date")
            base_fields.insert(idx + 1, "return_date")
        return base_fields

    def validate_field(self, field_name, user_input, collected):
        rules = self.validation_rules.get(field_name, {})
        field_type = rules.get("type", "text")
        # Apply validation based on field type
        if field_type == "city":
            return self.validate_city(user_input)
        elif field_type == "single_date":
            return self.validate_single_date(user_input)
        elif field_type == "number":
            min_val = rules.get("min", 0)
            max_val = rules.get("max", 100)
            return self.validate_number(user_input, min_val, max_val)
        elif field_type == "budget":
            return self.validate_budget(user_input)
        elif field_type == "choice":
            valid_options = rules.get("valid_options", [])
            return self.validate_choice(user_input, valid_options)
        elif field_type == "text":
            min_length = rules.get("min_length", 3)
            return self.validate_text(user_input, min_length)
        else:
            return True, user_input, ""

    def validate_city(self, text):
        # ...copy full city validation logic from main.py...
        text = text.strip()
        if len(text) < 2:
            return False, None, "City name too short"
        # For brevity, you can copy the full city list and fuzzy matching logic here
        return True, text, ""

    def validate_single_date(self, text):
        text = text.strip()
        date_formats = ["%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y/%m/%d", "%Y-%m-%d"]
        parsed_date = None
        for fmt in date_formats:
            try:
                parsed_date = dt.strptime(text, fmt)
                break
            except ValueError:
                continue
        if not parsed_date:
            return False, None, "Invalid date format. Please use dd/mm/yyyy (e.g., 25/12/2024)"
        if parsed_date.date() < dt.now().date():
            return False, None, "Date cannot be in the past"
        return True, parsed_date.strftime("%d/%m/%Y"), ""

    def validate_number(self, text, min_val=0, max_val=100):
        text = text.strip().lower()
        if text in ["none", "no", "zero", "nil"]:
            return True, "0", ""
        numbers = re.findall(r'\d+', text)
        if not numbers:
            return False, None, f"Please provide a number between {min_val} and {max_val}"
        try:
            num = int(numbers[0])
            if min_val <= num <= max_val:
                return True, str(num), ""
            else:
                return False, None, f"Number must be between {min_val} and {max_val}"
        except ValueError:
            return False, None, "Please provide a valid number"

    def validate_budget(self, text):
        text = text.strip().lower()
        if any(word in text for word in ["skip", "flexible", "no budget", "any", "doesn't matter"]):
            return True, "flexible", ""
        cleaned = re.sub(r'[₹$,\s]', '', text)
        numbers = re.findall(r'\d+', cleaned)
        if not numbers:
            return False, None, "Please provide budget amount in INR or say 'skip'"
        try:
            amount = int(numbers[0])
            if amount < 1000:
                return False, None, "Budget seems too low. Please provide realistic amount (min ₹1000)"
            elif amount > 10000000:
                return False, None, "Budget seems too high. Please provide reasonable amount"
            formatted = f"₹{amount:,}"
            return True, formatted, ""
        except ValueError:
            return False, None, "Please provide valid budget amount"

    def validate_choice(self, text, valid_options):
        text = text.strip().lower()
        trip_type_mapping = {
            "one way": "one-way",
            "oneway": "one-way",
            "single": "one-way",
            "return": "return",
            "round trip": "return",
            "roundtrip": "return",
            "round-trip": "return",
            "two way": "return",
            "both ways": "return"
        }
        if text in trip_type_mapping:
            return True, trip_type_mapping[text], ""
        for option in valid_options:
            if option.lower() in text or text in option.lower():
                return True, option, ""
        return False, None, f"Please choose from: {', '.join(valid_options)}"

    def validate_text(self, text, min_length=3):
        text = text.strip()
        if len(text) < min_length:
            return False, None, f"Please provide at least {min_length} characters"
        return True, text, ""

    def should_skip_field(self, field_name, collected):
        # For travel_planning, only skip return_date if trip_type is one-way
        if field_name == "return_date":
            trip_type = collected.get("trip_type", "").lower()
            return trip_type in ["one-way", "oneway"]
        return False

    def generate_field_prompt(self, field_name, collected, schema, validation_rule):
        # Use original prompt logic from main.py
        if field_name == "return_date":
            departure_date = collected.get("departure_date", "")
            return f"When do you want to return? Your departure date is {departure_date}. Please provide return date in dd/mm/yyyy format, after your departure date."
        else:
            format_hint = validation_rule.get("format", "")
            examples = validation_rule.get("examples", [])
            required = validation_rule.get("required", True)
            prompt = f"{schema.get(field_name, field_name)}"
            if format_hint:
                prompt += f" (Format: {format_hint})"
            if examples:
                prompt += f" Examples: {', '.join(examples)}."
            if not required:
                prompt += " (Optional, you can say 'skip')"
            return prompt

    def generate_insights(self, collected):
        # Dummy implementation, can be extended
        return "Check for off-peak travel dates for better deals!"
