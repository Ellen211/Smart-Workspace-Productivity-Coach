from google import genai
import os
import subprocess
import time


class SimpleCoachVoice:
    """Handles Text-to-Speech using direct subprocess calls to espeak."""
    def __init__(self):
        pass # No initialization needed for subprocess
        
    def say(self, message):
        print(f"\n[Gemini Coach]: {message}\n")
        try:
            # -ven (English), -s150 (speed 150 words per minute)
            subprocess.run(["espeak", "-ven", "-s150", message], check=False)
        except OSError:
            print("[Error: 'espeak' is not installed on this system]")


class ProductivityCoachLLM:
    def __init__(self, api_key=None):
        actual_key = api_key or os.getenv('GEMINI_API_KEY')
        
        if not actual_key:
            raise ValueError("No API Key found! Provide it as an argument or in a .env file.")
            
        self.client = genai.Client(api_key=actual_key)
        self.context = (
            "You are a friendly, witty, and supportive Workspace Productivity Coach. "
            "You receive data about a user's posture, distance from screen, and environment. "
            "Give a very short (1-2 sentences), encouraging tip based on the data. "
            "Keep it conversational and human-like."
        )

        self.last_call_time = 0
        self.cooldown_seconds = 30

    def get_advice(self, sensor_data):
        current_time = time.time()
        
        if current_time - self.last_call_time < self.cooldown_seconds:
            return "Maintain a good distance and keep your posture in check!"
        
        prompt = f"{self.context}\n\nStatus Update: {sensor_data}\nCoach's Advice:"
        
        try:
            response = self.client.models.generate_content(
                model='gemini-2.5-flash-lite',
                contents=prompt,
            )
            self.last_call_time = time.time()
            return response.text.strip()
        except Exception as e:
            return f"Error connecting to Gemini: {e}"


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    
    coach = ProductivityCoachLLM()
    voice = SimpleCoachVoice()
    
    test_advice = coach.get_advice("The user is slouching and the room is 80 degrees.")
    voice.say(test_advice)