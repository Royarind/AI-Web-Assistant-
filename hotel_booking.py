# hotel_booking.py

import re
from datetime import datetime as dt

class HotelBooking:
    def __init__(self, groq_client, **kwargs):
        self.groq_client = groq_client
        self.schema = {
            "location": "City or area for hotel search",
            "check_in": "Check-in date (dd/mm/yyyy)",
            "check_out": "Check-out date (dd/mm/yyyy)",
            "guests": "Number of guests",
            "room_type": "Type of room (single, double, suite, etc.)",
            "budget": "Your budget per night in INR (optional, say skip)",
            #"special_requests": "Any special requests (optional)"
        }
        self.validation_rules = {
            "location": {
                "type": "city",
                "required": True,
                "min_length": 3,
                "examples": ["Mumbai", "Goa", "Paris"],
                "error_msg": "Please enter a valid city or area for hotel search."
            },
            "check_in": {
                "type": "single_date",
                "required": True,
                "format": "dd/mm/yyyy",
                "examples": ["25/12/2024", "15/01/2025"],
                "error_msg": "Enter a valid check-in date in dd/mm/yyyy format."
            },
            "check_out": {
                "type": "single_date",
                "required": True,
                "format": "dd/mm/yyyy",
                "examples": ["30/12/2024", "20/01/2025"],
                "error_msg": "Enter a valid check-out date in dd/mm/yyyy format."
            },
            "guests": {
                "type": "number",
                "required": True,
                "min": 1,
                "max": 20,
                "examples": ["1", "2", "4"],
                "error_msg": "Enter the number of guests (1-20)."
            },
            "room_type": {
                "type": "choice",
                "required": False,
                "valid_options": ["single", "double", "suite", "family", "deluxe", "standard"],
                "examples": ["single", "double", "suite"],
                "error_msg": "Please specify room type: single, double, suite, etc."
            },
            "budget": {
                "type": "budget",
                "required": False,
                "min": 500,
                "max": 100000,
                "examples": ["2000", "5000", "skip"],
                "error_msg": "Please provide budget per night in INR or say 'skip'"
            },
            # "special_requests": {
            #     "type": "text",
            #     "required": False,
            #     "min_length": 3,
            #     "examples": ["sea view", "late check-in", "extra bed"],
            #     "error_msg": "Please specify any special requests or leave blank."
            # }
        }

    def get_required_fields(self, collected):
        base_fields = ["location", "check_in", "check_out", "guests", "room_type", "budget"]
        return [f for f in base_fields if f not in collected]

    def validate_field(self, field_name, user_input, collected):
        rules = self.validation_rules.get(field_name, {})
        field_type = rules.get("type", "text")
        if field_type == "city":
            return self.validate_city(user_input)
        elif field_type == "single_date":
            return self.validate_single_date(user_input)
        elif field_type == "number":
            min_val = rules.get("min", 1)
            max_val = rules.get("max", 20)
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
        text = text.strip()
        if len(text) < 2:
            return False, None, "City name too short"
        # For brevity, you can copy the full city list and fuzzy matching logic from travel_planning.py/main.py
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

    def validate_number(self, text, min_val=1, max_val=20):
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
            if amount < 500:
                return False, None, "Budget seems too low. Please provide realistic amount (min ₹500)"
            elif amount > 100000:
                return False, None, "Budget seems too high. Please provide reasonable amount"
            formatted = f"₹{amount:,}"
            return True, formatted, ""
        except ValueError:
            return False, None, "Please provide valid budget amount"

    def validate_choice(self, text, valid_options):
        text = text.strip().lower()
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
        # For hotel_booking, all fields are optional except required ones
        return False

    def generate_field_prompt(self, field_name, collected, schema, validation_rule):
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
        return "Consider booking early for better rates!"
