import os, json, sqlite3, datetime, asyncio, traceback, requests
import re
from typing import Dict, List, Any, Tuple
import streamlit as st
from groq import Groq
from datetime import datetime as dt, timedelta as td
import pandas as pd
from dotenv import load_dotenv
from travel_planning import TravelPlanning
from hotel_booking import HotelBooking

# --------------------------------------------------
# 0.  CONFIG & ENV
# --------------------------------------------------
load_dotenv()
OW_KEY     = os.getenv("OPENWEATHER_API_KEY")
GROQ_KEY   = os.getenv("GROQ_API_KEY")
if not GROQ_KEY or not OW_KEY:
    st.error("Set GROQ_API_KEY and OPENWEATHER_API_KEY in .env")
    st.stop()

DB_FILE    = "chat_memory.sqlite"
client     = Groq(api_key=GROQ_KEY)

# --------------------------------------------------
# 1.  SQLITE MEMORY
# --------------------------------------------------
def get_conn():
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.execute("""
    CREATE TABLE IF NOT EXISTS chat(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role TEXT,
        content TEXT,
        timestamp TEXT DEFAULT CURRENT_TIMESTAMP
    )""")
    return conn

def save_msg(role:str, content:str):
    conn = get_conn()
    conn.execute("INSERT INTO chat(role,content) VALUES(?,?)", (role,content))
    conn.commit()

def load_history() -> List[Dict[str,str]]:
    conn = get_conn()
    rows = conn.execute("SELECT role,content FROM chat ORDER BY id").fetchall()
    return [{"role":r[0], "content":r[1]} for r in rows]

def wipe_history():
    conn = get_conn()
    conn.execute("DELETE FROM chat")
    conn.commit()

# --------------------------------------------------

# Modular validation and schema integration


MODULE_CLASSES = {
    "travel_planning": TravelPlanning,
    "hotel_booking": HotelBooking
}

def get_module_instance(task, groq_client):
    cls = MODULE_CLASSES.get(task)
    if cls:
        return cls(groq_client)
    return None



# City list - add your cities here
CITIES = [
    # Major Indian Cities
    "Mumbai", "Delhi", "Bangalore", "Hyderabad", "Chennai", "Kolkata", "Pune", "Ahmedabad",
    "Jaipur", "Surat", "Lucknow", "Kanpur", "Nagpur", "Indore", "Thane", "Bhopal",
    "Visakhapatnam", "Pimpri-Chinchwad", "Patna", "Vadodara", "Ghaziabad", "Ludhiana",
    "Agra", "Nashik", "Faridabad", "Meerut", "Rajkot", "Kalyan-Dombivali", "Vasai-Virar",
    "Varanasi", "Srinagar", "Aurangabad", "Dhanbad", "Amritsar", "Navi Mumbai", "Allahabad",
    "Howrah", "Ranchi", "Gwalior", "Jabalpur", "Coimbatore", "Vijayawada", "Jodhpur",
    "Madurai", "Raipur", "Kota", "Guwahati", "Chandigarh", "Solapur", "Hubli-Dharwad",
    "Tiruchirappalli", "Bareilly", "Mysore", "Tiruppur", "Gurgaon", "Aligarh", "Jalandhar",
    "Bhubaneswar", "Salem", "Warangal", "Guntur", "Bhiwandi", "Saharanpur", "Gorakhpur",
    "Bikaner", "Amravati", "Noida", "Jamshedpur", "Bhilai", "Cuttack", "Firozabad",
    "Kochi", "Bhavnagar", "Dehradun", "Durgapur", "Asansol", "Nanded", "Kolhapur",
    "Ajmer", "Gulbarga", "Jamnagar", "Ujjain", "Loni", "Siliguri", "Jhansi", "Ulhasnagar",
    "Nellore", "Jammu", "Sangli-Miraj & Kupwad", "Belgaum", "Mangalore", "Ambattur",
    "Tirunelveli", "Malegaon", "Gaya", "Jalgaon", "Udaipur", "Maheshtala", "Adampur", "Agartala", 
    "Agatti Island", "Agra", "Ahmedabad", "Aizawl", "Amritsar", "Aurangabad", "Ayodhya", "Bagdogra", "Siliguri", 
    "Bareilly", "Bathinda", "Belagavi", "Bengaluru", "Bhopal", "Bhubaneswar", "Biju Patnaik (Bhubaneswar)", "Chandigarh", 
    "Chennai", "Coimbatore", "Cooch Behar", "Cuddapah", "Darbhanga", "Dehradun", "Deoghar", "Dibrugarh", "Dimapur", "Diu", 
    "Durgapur", "Gaya", "Goa", "Gondia", "Gorakhpur", "Guwahati", "Gwalior", "Hubli", "Hyderabad", "Imphal", "Indore", "Itanagar", 
    "Jaipur", "Jaisalmer", "Jammu", "Jharsuguda", "Jodhpur", "Kadapa", "Kannur", "Kanpur", "Khajuraho", "Kochi", "Kolhapur", "Kozhikode", 
    "Kurnool", "Leh", "Lucknow", "Madurai", "Mangaluru", "Mysuru", "Nagpur", "Nashik", "North Goa", "Pantnagar", "Patna", "Port Blair", "Prayagraj", "Allahabad", 
    "Puducherry", "Pune", "Raipur", "Rajahmundry", "Rajkot", "Ranchi", "Salem", "Shillong", "Shirdi", "Shivamogga", "Silchar", "Srinagar", "Surat", "Thiruvananthapuram", 
    "Tiruchirappalli", "Tirupati", "Tuticorin", "Udaipur", "Vadodara", "Varanasi", "Vijayawada", "Visakhapatnam",
    
    # International Cities (popular destinations)
    "Paris", "London", "New York", "Tokyo", "Dubai", "Singapore", "Bangkok", "Istanbul",
    "Rome", "Barcelona", "Amsterdam", "Berlin", "Vienna", "Prague", "Budapest", "Zurich",
    "Sydney", "Melbourne", "Toronto", "Vancouver", "Los Angeles", "San Francisco",
    "Miami", "Las Vegas", "Hong Kong", "Kuala Lumpur", "Seoul", "Beijing", "Shanghai",
    "Cairo", "Cape Town", "Nairobi", "Casablanca", "Marrakech", "Lisbon", "Madrid",
    "Athens", "Stockholm", "Copenhagen", "Oslo", "Helsinki", "Moscow", "St Petersburg",
    "Warsaw", "Krakow", "Dublin", "Edinburgh", "Manchester", "Liverpool", "Geneva",
    "Brussels", "Munich", "Frankfurt", "Hamburg", "Milan", "Venice", "Florence",
    "Naples", "Lisbon", "Porto", "Nice", "Lyon", "Marseille", "Montreal", "Ottawa",
    "Buenos Aires", "Rio de Janeiro", "São Paulo", "Lima", "Santiago", "Bogota",
    "Mexico City", "Cancun", "Havana", "Kingston", "San Juan", "Caracas", "Quito",
    
    # Add more cities as needed
    "Goa", "Manali", "Shimla", "Darjeeling", "Ooty", "Kodaikanal", "Munnar", "Rishikesh"
]

def validate_city(text: str) -> Tuple[bool, str]:
    """Validate city name against predefined city list"""
    text = text.strip()
    if len(text) < 2:
        return False, "City name too short"
    
    # Convert to title case for comparison
    text_title = text.title()
    
    # Direct match
    if text_title in CITIES:
        return True, text_title
    
    # Fuzzy matching - check if user input is close to any city name
    text_lower = text.lower()
    for city in CITIES:
        city_lower = city.lower()
        
        # Exact match (case insensitive)
        if text_lower == city_lower:
            return True, city
        
        # Partial match - user input is contained in city name
        if text_lower in city_lower and len(text_lower) >= 3:
            return True, city
        
        # City name is contained in user input (e.g., "New Delhi" contains "Delhi")
        if city_lower in text_lower and len(city_lower) >= 3:
            return True, city
        
        # Handle common abbreviations and variations
        city_variations = {
            "bombay": "Mumbai",
            "calcutta": "Kolkata", 
            "madras": "Chennai",
            "poona": "Pune",
            "bangalore": "Bangalore",
            "new delhi": "Delhi",
            "new york city": "New York",
            "nyc": "New York",
            "la": "Los Angeles",
            "san fran": "San Francisco",
            "sf": "San Francisco",
            "london uk": "London",
            "paris france": "Paris",
            "tokyo japan": "Tokyo",
            "mumbai": "Mumbai",
            "delhi india": "Delhi",
            "mumbai": "Mumbai",
            "del": "Delhi",
            "mum": "Mumbai",
            "bom": "Mumbai",
            "ada": "Adampur",
            "agr": "Agra",
            "ahm": "Ahmedabad",
            "aiz": "Aizawl",
            "amr": "Amritsar",
            "aur": "Aurangabad",
            "ayo": "Ayodhya",
            "bag": "Bagdogra (Siliguri)",
            "bar": "Bareilly",
            "bat": "Bathinda",
            "bel": "Belagavi",
            "ben": "Bengaluru",
            "bho": "Bhopal",
            "bhu": "Bhubaneswar",
            "cha": "Chandigarh",
            "che": "Chennai",
            "coi": "Coimbatore",
            "cud": "Cuddapah",
            "dib": "Dibrugarh",
            "dim": "Dimapur",
            "diu": "Diu",
            "dur": "Durgapur",
            "gay": "Gaya",
            "goa": "Goa",
            "gon": "Gondia",
            "gor": "Gorakhpur",
            "hub": "Hubli",
            "hyd": "Hyderabad",
            "imp": "Imphal",
            "ita": "Itanagar",
            "jam": "Jammu",
            "jod": "Jodhpur",
            "kad": "Kadapa",
            "koc": "Kochi",
            "kol": "Kolhapur",
            "koz": "Kozhikode",
            "kur": "Kurnool",
            "leh": "Leh",
            "luc": "Lucknow",
            "mad": "Madurai",
            "man": "Mangaluru",
            "mys": "Mysuru",
            "nag": "Nagpur",
            "nas": "Nashik",
            "pan": "Pantnagar",
            "pat": "Patna",
            "por": "Port Blair",
            "pra": "Prayagraj (Allahabad)",
            "pud": "Puducherry",
            "pun": "Pune",
            "rai": "Raipur",
            "raj": "Rajkot",
            "ran": "Ranchi",
            "sal": "Salem",
            "shi": "Shillong",
            "sil": "Silchar",
            "sri": "Srinagar",
            "sur": "Surat",
            "thi": "Thiruvananthapuram",
            "tut": "Tuticorin",
            "uda": "Udaipur",
            "vad": "Vadodara",
            "var": "Varanasi",
            "vij": "Vijayawada",
            "vis": "Visakhapatnam",
            }
        
        if text_lower in city_variations:
            return True, city_variations[text_lower]
    
    # If no match found, suggest closest matches
    suggestions = []
    for city in CITIES:
        if city.lower().startswith(text_lower[:3]) and len(text) >= 3:
            suggestions.append(city)
    
    if suggestions:
        return False, f"City not found. Did you mean: {', '.join(suggestions[:3])}?"
    
    return False, "City not found. Please provide a valid city name from the supported list."

# Simple single date validation function
def validate_single_date(text: str) -> Tuple[bool, str]:
    """Validate a single date input"""
    text = text.strip()
    
    # Check for vague terms
    vague_terms = ["next week", "next month", "soon", "later", "sometime", "maybe", "tomorrow"]
    if any(term in text.lower() for term in vague_terms):
        return False, "Please provide specific date instead of vague terms"
    
    # List of supported date formats
    date_formats = [
        "%d/%m/%Y",    # 25/12/2024
        "%d-%m-%Y",    # 25-12-2024  
        "%d.%m.%Y",    # 25.12.2024
        "%Y/%m/%d",    # 2024/12/25
        "%Y-%m-%d",    # 2024-12-25
    ]
    
    parsed_date = None
    for fmt in date_formats:
        try:
            parsed_date = dt.strptime(text, fmt)
            break
        except ValueError:
            continue
    
    if not parsed_date:
        return False, "Invalid date format. Please use dd/mm/yyyy (e.g., 25/12/2024)"
    
    # Check if date is in the past
    if parsed_date.date() < dt.now().date():
        return False, "Date cannot be in the past"
    
    # Return formatted date
    return True, parsed_date.strftime("%d/%m/%Y")

def validate_date_range(text: str) -> Tuple[bool, str]:
    """Simple date validation - handles both single dates and date ranges"""
    text = text.strip()
    
    # Check for vague terms first
    vague_terms = ["next week", "next month", "soon", "later", "sometime", "maybe", "tomorrow"]
    if any(term in text.lower() for term in vague_terms):
        return False, "Please provide specific dates instead of vague terms"
    
    def parse_date(date_str):
        """Parse a single date string into datetime object"""
        date_str = date_str.strip()
        
        # List of supported date formats
        date_formats = [
            "%d/%m/%Y",    # 25/12/2024
            "%d-%m-%Y",    # 25-12-2024  
            "%d.%m.%Y",    # 25.12.2024
            "%Y/%m/%d",    # 2024/12/25
            "%Y-%m-%d",    # 2024-12-25
        ]
        
        for fmt in date_formats:
            try:
                return dt.strptime(date_str, fmt)
            except ValueError:
                continue
        return None
    
    # Check if it's a date range (contains separators)
    range_separators = [" to ", " - ", " till ", " until ", ",", " and ", "--", "to"]
    
    is_range = False
    start_str = ""
    end_str = ""
    
    # Look for range separators
    for sep in range_separators:
        if sep in text:
            parts = text.split(sep, 1)  # Split only on first occurrence
            if len(parts) == 2:
                start_str = parts[0].strip()
                end_str = parts[1].strip()
                is_range = True
                break
    
    if not is_range:
        # Single date
        single_date = parse_date(text)
        if not single_date:
            return False, "Invalid date format. Please use dd/mm/yyyy (e.g., 25/12/2024)"
        
        # Check if date is in the past
        if single_date.date() < dt.now().date():
            return False, "Date cannot be in the past"
        
        # Return formatted single date
        return True, single_date.strftime("%d/%m/%Y")
    
    else:
        # Date range
        if not start_str or not end_str:
            return False, "Please provide both start and end dates (e.g., 25/12/2024 to 30/12/2024)"
        
        start_date = parse_date(start_str)
        end_date = parse_date(end_str)
        
        if not start_date:
            return False, f"Invalid start date format: '{start_str}'. Use dd/mm/yyyy"
        
        if not end_date:
            return False, f"Invalid end date format: '{end_str}'. Use dd/mm/yyyy"
        
        # Validate date logic
        if start_date.date() < dt.now().date():
            return False, "Start date cannot be in the past"
        
        if end_date.date() <= start_date.date():
            return False, "End date must be after start date"
        
        # Return formatted date range
        return True, f"{start_date.strftime('%d/%m/%Y')} to {end_date.strftime('%d/%m/%Y')}"

def validate_number(text: str, min_val: int = 0, max_val: int = 100) -> Tuple[bool, str]:
    """Validate numeric input"""
    text = text.strip().lower()
    
    # Handle common text responses
    if text in ["none", "no", "zero", "nil"]:
        return True, "0"
    
    # Extract number from text
    numbers = re.findall(r'\d+', text)
    if not numbers:
        return False, f"Please provide a number between {min_val} and {max_val}"
    
    try:
        num = int(numbers[0])
        if min_val <= num <= max_val:
            return True, str(num)
        else:
            return False, f"Number must be between {min_val} and {max_val}"
    except ValueError:
        return False, "Please provide a valid number"

def validate_budget(text: str) -> Tuple[bool, str]:
    """Validate budget input"""
    text = text.strip().lower()
    
    # Handle skip responses
    if any(word in text for word in ["skip", "flexible", "no budget", "any", "doesn't matter"]):
        return True, "flexible"
    
    # Remove currency symbols and commas
    cleaned = re.sub(r'[₹$,\s]', '', text)
    numbers = re.findall(r'\d+', cleaned)
    
    if not numbers:
        return False, "Please provide budget amount in INR or say 'skip'"
    
    try:
        amount = int(numbers[0])
        if amount < 1000:
            return False, "Budget seems too low. Please provide realistic amount (min ₹1000)"
        elif amount > 10000000:
            return False, "Budget seems too high. Please provide reasonable amount"
        
        # Format with commas for readability
        formatted = f"₹{amount:,}"
        return True, formatted
    except ValueError:
        return False, "Please provide valid budget amount"

def validate_choice(text: str, valid_options: List[str]) -> Tuple[bool, str]:
    """Validate choice against valid options"""
    text = text.strip().lower()
    
    # Special handling for trip_type normalization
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
    
    # Check for trip type mapping first
    if text in trip_type_mapping:
        return True, trip_type_mapping[text]
    
    for option in valid_options:
        if option.lower() in text or text in option.lower():
            return True, option
    
    return False, f"Please choose from: {', '.join(valid_options)}"

def validate_text(text: str, min_length: int = 3) -> Tuple[bool, str]:
    """Validate text input"""
    text = text.strip()
    
    if len(text) < min_length:
        return False, f"Please provide at least {min_length} characters"
    
    return True, text

def comprehensive_validator(task_type: str, field_name: str, user_input: str) -> Tuple[bool, str, str]:
    """
    Modular validation using the appropriate module class
    Returns: (is_valid, processed_value, error_message)
    """
    groq_client = client
    collected = st.session_state.get("collected", {})
    module = get_module_instance(task_type, groq_client)
    if module:
        is_valid, result, error_msg = module.validate_field(field_name, user_input, collected)
        if not is_valid:
            rules = module.validation_rules.get(field_name, {})
            examples = rules.get("examples", [])
            error_msg = rules.get("error_msg", error_msg)
            if examples:
                error_msg += f"\n\nExamples: {', '.join(examples)}"
            return False, "", error_msg
        return True, result, ""
    return True, user_input, ""

def validate_conditional_fields(task_type: str, collected: dict, field_name: str, user_input: str) -> Tuple[bool, str, str]:
    """
    Handle conditional validation based on previously collected data
    """
    if task_type != "travel_planning":
        return comprehensive_validator(task_type, field_name, user_input)
    
    # Special handling for return_date validation
    if field_name == "return_date":
        # First validate the date format
        is_valid, result = validate_single_date(user_input)
        if not is_valid:
            return False, "", result
        
        # Check if return date is after departure date
        departure_date_str = collected.get("departure_date", "")
        if departure_date_str:
            try:
                departure_date = dt.strptime(departure_date_str, "%d/%m/%Y")
                return_date = dt.strptime(result, "%d/%m/%Y")
                
                if return_date.date() <= departure_date.date():
                    return False, "", "Return date must be after departure date"
                    
            except ValueError:
                pass  # If parsing fails, just accept the date
        
        return True, result, ""
    
    # For all other fields, use standard validation
    return comprehensive_validator(task_type, field_name, user_input)

def get_required_fields(collected: dict) -> List[str]:
    """Return list of required fields based on collected data"""
    base_fields = ["origin", "destination", "trip_type", "departure_date", 
                   "transportation", "accommodation", "adults", "children"]
    
    trip_type = collected.get("trip_type", "").lower()
    
    # Add return_date only if trip_type is return
    if trip_type in ["return", "round-trip", "roundtrip"]:
        # Insert return_date after departure_date
        idx = base_fields.index("departure_date")
        base_fields.insert(idx + 1, "return_date")
    
    return base_fields

def llm_assisted_validation(field_name: str, user_input: str, validation_rule: dict) -> str:
    """Use LLM to provide helpful validation guidance"""
    prompt = f"""
You are a helpful data validation assistant. A user provided this input for "{field_name}": "{user_input}"

The validation rule is: {json.dumps(validation_rule, indent=2)}

The input failed validation. Please provide a helpful, friendly message explaining:
1. What's wrong with their input
2. The correct format expected
3. A specific example they can use

Keep the response under 2 sentences and be encouraging.
"""
    
    try:
        messages = [{"role": "user", "content": prompt}]
        return llm_chat(messages, model="llama-3.3-70b-versatile")
    except:
        return validation_rule.get("error_msg", "Please provide valid input")

# --------------------------------------------------
# 3.  TASK & SCHEMA UTILS
# --------------------------------------------------
TASK_KEYWORDS = {
    "flight_booking": [
        "flight", "book flight", "air ticket", "plane ticket", "cheap flights",
        "book airline", "air travel", "fly to", "place", "book ticket",
        "domestic flight", "international flight", "airfare"
    ],
    "hotel_booking": [
        "hotel", "book hotel", "stay", "room booking", "accommodation",
        "resort", "lodging", "guesthouse", "bnb", "motel",
        "villa", "hostel", "luxury stay", "budget hotel"
    ],
    "job_application": [
        "job", "apply", "career", "vacancy", "work opportunity",
        "recruitment", "employment", "hiring", "submit resume", "job post",
        "internship", "freelance job", "part-time work", "full-time job"
    ],
    "form_filling": [
        "form", "fill form", "application", "signup", "registration",
        "submit details", "survey form", "online application", "enter info",
        "feedback form", "join", "subscribe"
    ],
    "news_analysis": [
        "news", "analyze news", "headlines", "breaking news",
        "current events", "articles", "news summary", "press release",
        "latest updates", "media coverage", "news trends", "fact check"
    ],
    "price_comparison": [
        "compare", "price", "cost", "check rates", "best deal",
        "cheapest option", "discount", "offers", "pricing", "budget",
        "value for money", "lowest price", "deal of the day"
    ],
    "general_scraping": [
        "scrape", "data", "extract", "crawl website", "collect info",
        "parse content", "gather data", "web scrape", "fetch info",
        "download content", "harvest data"
    ],
    "travel_planning": [
        "travel", "plan trip", "itinerary", "holiday plan",
        "vacation", "tour", "sightseeing", "journey", "trip planner",
        "tourist spots", "guide", "explore", "road trip"
    ],
    "market_research": [
        "market", "research", "survey", "consumer insights", "business trends",
        "competitor analysis", "industry data", "customer feedback",
        "market analysis", "demand study", "product research"
    ],
    "shopping_deals": [
        "shopping", "buy online", "ecommerce", "discounts", "coupons",
        "offers", "deals", "sale", "cart", "checkout",
        "Amazon", "Flipkart", "Myntra", "best buy"
    ],
    "education_courses": [
        "course", "learn", "education", "training", "tutorial",
        "study online", "MOOC", "class", "workshop", "certificate",
        "Udemy", "Coursera", "edX", "skill upgrade"
    ],
    "social_media_monitoring": [
        "social media", "trending", "hashtags", "Instagram", "Twitter", "X",
        "Facebook", "LinkedIn", "post analysis", "engagement", "sentiment",
        "followers", "influencer", "viral content"
    ],
    "real_estate": [
        "house", "apartment", "flat", "villa", "real estate",
        "rent", "buy property", "sell property", "broker", "agent",
        "housing", "plot", "land", "commercial space"
    ],
    "finance_investment": [
        "stock", "shares", "mutual fund", "crypto", "bitcoin",
        "trading", "investment", "portfolio", "bank", "insurance",
        "loans", "mortgage", "credit card", "wealth management"
    ],
    "health_fitness": [
        "health", "fitness", "workout", "diet", "nutrition",
        "exercise", "wellness", "mental health", "yoga", "gym",
        "weight loss", "healthy living", "medical advice"
    ]
}

def detect_task(user:str)->str:
    user = user.lower()
    for task,kws in TASK_KEYWORDS.items():
        if any(k in user for k in kws):
            return task
    return "unknown"

def get_forecast(city:str, start:str, end:str)->List[dict]:
    """Returns daily aggregates for date range (inclusive)."""
    url = OW_FORECAST.format(city)
    r = requests.get(url, timeout=10); r.raise_for_status()
    data = r.json()
    
    # Parse dates - convert from dd/mm/yyyy to datetime
    start_dt = dt.strptime(start, "%d/%m/%Y")
    end_dt = dt.strptime(end, "%d/%m/%Y")
    
    days = (end_dt-start_dt).days+1
    agg = [[] for _ in range(days)]
    for item in data["list"]:
        ts  = dt.fromtimestamp(item["dt"])
        if start_dt.date() <= ts.date() <= end_dt.date():
            idx = (ts.date()-start_dt.date()).days
            if 0 <= idx < len(agg):
                agg[idx].append(item)
    out = []
    for idx,recs in enumerate(agg):
        if not recs: continue
        temps = [r["main"]["temp"] for r in recs]
        weaths= [r["weather"][0]["description"] for r in recs]
        date  = start_dt + td(days=idx)
        out.append({
            "date":date.strftime("%d/%m/%Y"),
            "min":round(min(temps),1),
            "max":round(max(temps),1),
            "avg":round(sum(temps)/len(temps),1),
            "weather":max(set(weaths), key=weaths.count)
        })
    return out

# --------------------------------------------------
# 5.  LLM HELPERS
# --------------------------------------------------
def llm_chat(messages:List[Dict[str,str]], model="llama-3.3-70b-versatile")->str:
    resp = client.chat.completions.create(model=model, messages=messages, temperature=0.7)
    return resp.choices[0].message.content

def build_insight(destination:str, forecast:List[dict], transportation:str, interests:str)->str:
    prompt = f"""
You are a friendly travel advisor.
Destination: {destination}
Transportation: {transportation}
Interests: {interests}
Weather forecast:
{json.dumps(forecast, indent=2)}

Give a short 2-3 sentence suggestion on what to do and what to pack based on the weather and interests.
"""
    return llm_chat([{"role":"user","content":prompt}])

# --------------------------------------------------
# 6.  STREAMLIT CHAT UI
# --------------------------------------------------
st.set_page_config(page_title="AI Assistant MVP", layout="centered")
st.title("🧠 AI Assistant (MVP)")

if st.sidebar.button("Clear memory"):
    wipe_history()
    for k in ("task", "schema", "collected", "waiting_for_key", "last_saved", "processing", "validation_attempts"):
        if k in st.session_state:
            if k == "collected":
                st.session_state[k] = {}
            elif k == "validation_attempts":
                st.session_state[k] = {}
            else:
                st.session_state[k] = None
    st.rerun()

# display history
history = load_history()
for msg in history:
    with st.chat_message(msg["role"]):
        if msg["role"] == "assistant" and "JSON ready" in msg["content"]:
            st.success("All set! Here is your JSON:")
            # Skip displaying "JSON ready" message
        else:
            st.write(msg["content"])

# ---------- state initialization ----------
for k in ("task", "schema", "collected", "waiting_for_key", "last_saved", "processing", "validation_attempts"):
    if k not in st.session_state:
        if k in ["collected", "validation_attempts"]:
            st.session_state[k] = {}
        else:
            st.session_state[k] = None

###############################################################################
# ENHANCED CHAT TURN WITH VALIDATION
###############################################################################
user = st.chat_input("Ask me anything …")

# ---------- 0.  task already active ----------
if st.session_state.get("task") and st.session_state.task != "unknown":
    task      = st.session_state.task
    schema    = st.session_state.get("schema", {})
    collected = st.session_state.get("collected", {})
    attempts  = st.session_state.get("validation_attempts", {})

    # 0-a.  save answer and validate **once per turn**
    if user and st.session_state.get("last_saved") != user:
        save_msg("user", user)
        with st.chat_message("user"):
            st.write(user)
        
        # Validate the response for the field we were waiting for
        if st.session_state.get("waiting_for_key"):
            field_name = st.session_state.waiting_for_key
            
            # Comprehensive validation
            is_valid, processed_value, error_msg = comprehensive_validator(task, field_name, user)
            
            if is_valid:
                # Store the validated and processed response
                collected[field_name] = processed_value
                st.session_state.waiting_for_key = None  # Clear after storing
                st.session_state.collected = collected  # Update session state
                st.session_state.processing = True  # Flag to process next step
                # Reset attempts for this field
                if field_name in attempts:
                    del attempts[field_name]
                    st.session_state.validation_attempts = attempts
            else:
                # Track validation attempts
                attempts[field_name] = attempts.get(field_name, 0) + 1
                st.session_state.validation_attempts = attempts

                # Show error with helpful guidance
                with st.chat_message("assistant"):
                    module = get_module_instance(task, client)
                    if field_name == "date_range":
                        st.error(f"❌ {error_msg}")
                        retry_msg = f"Please try again: **{schema.get(field_name, 'Please provide the required information.')}**"
                        st.write(retry_msg)
                        save_msg("assistant", f"❌ {error_msg}\n\n{retry_msg}")
                    elif attempts[field_name] <= 2:
                        st.error(f"❌ {error_msg}")
                        retry_msg = f"Let me ask again: **{schema.get(field_name, 'Please provide the required information.')}**"
                        st.write(retry_msg)
                        save_msg("assistant", f"❌ {error_msg}\n\n{retry_msg}")
                    else:
                        validation_rule = module.validation_rules.get(field_name, {}) if module else {}
                        llm_guidance = llm_assisted_validation(field_name, user, validation_rule)
                        st.error(f"❌ {llm_guidance}")
                        retry_msg = f"Let me try once more: **{schema.get(field_name, 'Please provide the required information.')}**"
                        st.write(retry_msg)
                        save_msg("assistant", f"❌ {llm_guidance}\n\n{retry_msg}")
                
                # Keep waiting for the same field
                st.session_state.last_saved = user  # Mark as saved to prevent re-processing
                st.stop()  # Don't rerun, just wait for next input
        
        st.session_state.last_saved = user   # mark saved
        st.rerun()                          # let Streamlit cycle once

    # 0-b.  find next missing field (only when processing and not waiting)
    if st.session_state.get("processing") and not st.session_state.get("waiting_for_key"):
        # Get required fields based on trip_type
        module = get_module_instance(task, client)
        required_fields = module.get_required_fields(collected) if module else get_required_fields(collected)
        missing = [k for k in required_fields if not collected.get(k)]
        
        if missing:
            next_key = missing[0]
            
            # Skip return_date if trip_type is one-way
            trip_type = collected.get("trip_type", "").lower()
            if next_key == "return_date" and trip_type in ["one-way", "oneway"]:
                # Skip return_date for one-way trips
                if len(missing) > 1:
                    next_key = missing[1]
                else:
                    missing = []  # No more fields needed
            
            if missing and next_key:
                # Get validation rule for enhanced prompting
                validation_rule = module.validation_rules.get(next_key, {}) if module else {}
                examples = validation_rule.get("examples", [])
                format_hint = validation_rule.get("format", "")
                # Special prompting for return_date (only for travel_planning)
                if next_key == "return_date" and task == "travel_planning":
                    departure_date = collected.get("departure_date", "")
                    sys_prompt = f"""You are a friendly travel-assistant chat-bot.
    Current task: {task}
    Already collected: {json.dumps(collected, indent=2, ensure_ascii=False)}

    The user is booking a return trip. Their departure date is {departure_date}.
    Ask them for their return date in a natural way.
    Mention the format (dd/mm/yyyy) and that it should be after their departure date.
    Keep it short and friendly."""
                else:
                    question = module.schema.get(next_key, f"Please provide {next_key}.") if module else schema.get(next_key, f"Please provide {next_key}.")
                    sys_prompt = f"""You are a friendly assistant chat-bot.
    Current task: {task}
    Already collected: {json.dumps(collected, indent=2, ensure_ascii=False)}

    Next required field: "{next_key}"
    Question to ask: {question}

    Additional context:
    - Expected format: {format_hint}
    - Examples: {', '.join(examples) if examples else 'N/A'}
    - Required: {validation_rule.get('required', True)}

    Ask the user a short, natural, single question to obtain this value.
    Include format hints and examples naturally in your question.
    If the field is optional, mention they can say 'skip'.
    Do NOT repeat what you already know."""

                messages = [{"role": "system", "content": sys_prompt}]
                reply = llm_chat(messages)

                with st.chat_message("assistant"):
                    st.write(reply)
                    save_msg("assistant", reply)
                st.session_state.waiting_for_key = next_key
                st.session_state.processing = False  # Clear processing flag
            else:
                # No more required fields, proceed to JSON generation
                st.session_state.processing = False
                # Trigger the completion logic in the next section
        else:
            # All required fields collected, proceed to JSON generation
            st.session_state.processing = False
        # 0-c.  all done → JSON + insight
        if not st.session_state.get("processing") and not st.session_state.get("waiting_for_key") and st.session_state.get("task"):
            module = get_module_instance(task, client)
            required_fields = module.get_required_fields(collected) if module else get_required_fields(collected)
            missing = [k for k in required_fields if not collected.get(k)]
            
            # Skip return_date if trip_type is one-way
            trip_type = collected.get("trip_type", "").lower()
            if "return_date" in missing and trip_type in ["one-way", "oneway"]:
                missing.remove("return_date")
            
            if not missing:  # All required fields collected

                out = {"task_type": task, "inputs": collected.copy()}
                with st.chat_message("assistant"):
                    st.success("All set! Here is your JSON:")
                    st.json(out)
                    save_msg("assistant", "JSON ready – see above.")

                # Only run weather logic for travel_planning
                if task == "travel_planning":
                    departure_date = collected.get("departure_date", "")
                    return_date = collected.get("return_date", "")
                    weather_start = None
                    weather_end = None
                    if departure_date:
                        try:
                            start_dt = dt.strptime(departure_date, "%d/%m/%Y")
                            weather_start = start_dt.strftime("%Y-%m-%d")
                            if return_date:
                                end_dt = dt.strptime(return_date, "%d/%m/%Y")
                                weather_end = end_dt.strftime("%Y-%m-%d")
                            else:
                                weather_end = weather_start
                        except:
                            weather_start = weather_end = None
                    dest = collected.get("destination", "")
                    if dest and weather_start and weather_end:
                        try:
                            OW_FORECAST = f"https://api.openweathermap.org/data/2.5/forecast?units=metric&appid={OW_KEY}&q={{}}"
                            url = OW_FORECAST.format(dest)
                            r = requests.get(url, timeout=10)
                            r.raise_for_status()
                            forecast = get_forecast(dest, departure_date, return_date if return_date else departure_date)
                            if forecast:
                                insight = build_insight(dest, forecast,
                                                    collected.get("transportation", ""),
                                                    collected.get("interests", ""))
                                with st.chat_message("assistant"):
                                    st.markdown("**LLM Suggestion:**  \n" + insight)
                                    save_msg("assistant", "LLM Suggestion: " + insight)
                        except Exception as e:
                            with st.chat_message("assistant"):
                                error_msg = f"Weather forecast unavailable: {str(e)}. But here's your travel info!"
                                st.warning(error_msg)
                                save_msg("assistant", error_msg)

                # reset for next request
                for k in ("task", "schema", "collected", "waiting_for_key", "last_saved", "processing", "validation_attempts"):
                    if k in st.session_state:
                        if k in ["collected", "validation_attempts"]:
                            st.session_state[k] = {}
                        else:
                            st.session_state[k] = None
# ---------- 1.  very first message ----------
elif user:
    save_msg("user", user)
    with st.chat_message("user"):
        st.write(user)

    task = detect_task(user)
    if task == "unknown":
        with st.chat_message("assistant"):
            reply = "I couldn't figure out the task. Could you mention keywords like travel, flight, hotel, job, etc.?"
            st.write(reply)
            save_msg("assistant", reply)
    else:
        st.session_state.task = task
        module = get_module_instance(task, client)
        st.session_state.schema = module.schema if module else {}
        st.session_state.collected = {}
        st.session_state.waiting_for_key = None
        st.session_state.last_saved = None
        st.session_state.processing = True  # Set flag to start processing
        st.session_state.validation_attempts = {}
        with st.chat_message("assistant"):
            msg = f"Got it — **{task}**. Let me gather the details."
            st.write(msg)
            save_msg("assistant", msg)
    st.rerun()