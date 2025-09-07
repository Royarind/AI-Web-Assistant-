# AI Assistant MVP - Modular Architecture

A modular AI assistant built with Streamlit that can handle multiple task types through a plugin-like architecture.

## Architecture Overview

The codebase is structured for modularity and easy extensibility:

```
├── main.py              # Core Streamlit application
├── config.py           # Configuration and task registry
├── utils.py            # Shared utility functions
├── base_task.py        # Abstract base class for task modules
├── travel_planning.py  # Travel planning task module
├── hotel_booking.py    # Hotel booking task module (example)
├── requirements.txt    # Python dependencies
├── .env               # Environment variables (create this)
└── README.md          # This file
```

## Features

### Currently Implemented
- **Travel Planning**: Complete trip planning with weather insights
- **Hotel Booking**: Hotel search and booking assistance (example implementation)

### Core Functionality
- Persistent chat memory with SQLite
- Robust field validation system
- LLM-powered assistance and error guidance
- Weather API integration for travel planning
- Modular task system for easy extension

## Setup Instructions

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set Up Environment Variables
Create a `.env` file in the root directory:

```bash
# Required
GROQ_API_KEY=your_groq_api_key_here

# Optional (for specific features)
OPENWEATHER_API_KEY=your_openweather_key_here  # For travel planning weather
```

### 3. Run the Application
```bash
streamlit run main.py
```

## Adding New Task Types

### Step 1: Create Task Module
Create a new file (e.g., `flight_booking.py`) that inherits from `BaseTask`:

```python
from base_task import BaseTask
from typing import Dict, List, Tuple

class FlightBooking(BaseTask):
    def __init__(self, groq_client, **kwargs):
        super().__init__(groq_client, **kwargs)
        
        # Define your schema
        self.schema = {
            "origin": "Where are you flying from?",
            "destination": "Where are you flying to?",
            # ... more fields
        }
        
        # Define validation rules
        self.validation_rules = {
            "origin": {
                "type": "text",
                "required": True,
                "examples": ["Mumbai", "Delhi"],
                "error_msg": "Please provide departure city"
            },
            # ... more rules
        }
    
    def validate_field(self, field_name: str, user_input: str, collected: dict):
        # Implement field validation logic
        pass
    
    def get_required_fields(self, collected: dict):
        # Return list of required fields
        return ["origin", "destination", "departure_date"]
    
    def generate_insights(self, collected: dict):
        # Generate additional insights (optional)
        return ""
```

### Step 2: Register in Configuration
Add your task to `config.py`:

```python
AVAILABLE_TASK_MODULES = {
    # ... existing tasks
    "flight_booking": {
        "module": "flight_booking",
        "class": "FlightBooking", 
        "description": "Search and book flight tickets",
        "keywords": [
            "flight", "book flight", "air ticket", "plane ticket"
        ],
        "requires": ["GROQ_API_KEY"]  # Required env vars
    }
}
```

### Step 3: Test Integration
The task will automatically be available in the main application. The system will:
- Detect the task from user keywords
- Load the module dynamically
- Validate environment variables
- Handle the complete conversation flow

## Task Module Requirements

Each task module must implement:

1. **validate_field()**: Validate individual field inputs
2. **get_required_fields()**: Return list of required fields
3. **schema**: Dictionary mapping field names to questions
4. **validation_rules**: Dictionary with validation configuration

Optional methods:
- **should_skip_field()**: Skip fields based on conditions
- **generate_field_prompt()**: Custom prompts for specific fields
- **generate_insights()**: Additional insights after completion

## Environment Variables

| Variable | Required | Purpose |
|----------|----------|---------|
| `GROQ_API_KEY` | Yes | LLM API access |
| `OPENWEATHER_API_KEY` | No | Weather data for travel planning |

## Database

The application uses SQLite for chat memory storage:
- File: `chat_memory.sqlite`
- Automatically created on first run
- Stores conversation history across sessions

## Development Guidelines

### Validation System
- Use the comprehensive validation system for consistent UX
- Implement proper error messages with examples
- Support common input variations (dates, numbers, choices)

### Error Handling
- Always provide helpful error messages
- Use LLM assistance for complex validation failures
- Implement graceful degradation for missing features

### Code Organization
- Keep task-specific logic in individual modules
- Use shared utilities for common operations
- Follow the established patterns for consistency

## Current Limitations

1. Only 2 task types fully implemented
2. Weather API only supports OpenWeather
3. No authentication system
4. Single-user chat interface
5. No data export functionality

## Future Enhancements

- Add remaining 13+ task types
- Implement multi-user support
- Add data export/import features
- Create admin dashboard
- Add API rate limiting
- Implement caching system

## Troubleshooting

### Common Issues
1. **Missing Environment Variables**: Check `.env` file and required variables
2. **Task Not Available**: Ensure module is implemented and registered in `config.py`
3. **Validation Errors**: Check validation rules match expected input format
4. **Import Errors**: Verify all dependencies are installed

### Debug Information
The sidebar shows:
- Available implemented tasks
- System status
- Task implementation count

Use "Clear memory" to reset conversation state during development.

## Contributing

When adding new task types:
1. Follow the established architecture patterns
2. Implement comprehensive validation
3. Add proper error handling
4. Update configuration files
5. Test integration with main application
6. Document any new dependencies