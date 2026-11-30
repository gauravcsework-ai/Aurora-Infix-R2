import pyttsx3
import threading

def initialize_voice(gender="female", rate=155, volume=1.0):
    voice_names = {
        "female": ["zira", "hazel", "susan", "heera"],
        "male": ["david", "mark", "guy"]
    }
    return {
        "gender": gender.lower(),
        "rate": rate,
        "volume": volume,
        "voice_names": voice_names
    }

AURORA_VOICE = initialize_voice(gender="female", rate=155, volume=1.0)

def speak(text, gender=None, rate=None, volume=None):
    settings = AURORA_VOICE.copy()
    if gender:
        settings["gender"] = gender.lower()
    if rate is not None:
        settings["rate"] = rate
    if volume is not None:
        settings["volume"] = volume
    def run_speech():
        try:
            engine = pyttsx3.init("sapi5")
            engine.setProperty("rate", settings["rate"])
            engine.setProperty("volume", settings["volume"])
            voices = engine.getProperty("voices")
            selected_voice = None
            for voice in voices:
                if any(name in voice.name.lower() for name in settings["voice_names"].get(settings["gender"], [])):
                    selected_voice = voice
                    break
            if selected_voice:
                engine.setProperty("voice", selected_voice.id)
            else:
                print(f"Aurora: Preferred {settings['gender']} voice not found. Using default voice.")
            engine.say(str(text))
            engine.runAndWait()
            engine.stop()
        except Exception as e:
            print(f"Aurora Voice Error: {e}")
    print(f"Aurora: {text}", flush=True)
    thread = threading.Thread(target=run_speech)
    thread.start()
    thread.join()

if __name__ == "__main__":
    speak("Hello! I am Aurora, your personal AI assistant.")
    speak("It's wonderful to have you here.")
    speak("How can I help you today?")
    speak("Testing male voice.", gender="male")
    speak("Testing female voice.", gender="female")
    speak("Speaking slowly.", rate=130)