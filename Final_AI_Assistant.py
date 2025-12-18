import os
import tempfile
import sounddevice as sd
import soundfile as sf
import time
import subprocess  
from openai import OpenAI
import mutagen.mp3  

API_key = "YOUR_API_KEY"
client = OpenAI(api_key=API_key)

def get_mp3_duration(filepath):
    
    try:
        audio = mutagen.mp3.MP3(filepath)
        return audio.info.length
    except mutagen.mp3.HeaderNotFoundError:
        print(f"Error: Invalid or corrupted MP3 file: {filepath}")
        return 0  
    except FileNotFoundError:
        print(f"Error: File not found: {filepath}")
        return 0  
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return 0 

def record_audio(duration=5, filename="recording.wav"):
    fs = 44100  
    print(f"Recording for {duration} seconds...")
    recording = sd.rec(int(duration * fs), samplerate=fs, channels=1)
    sd.wait()
    sf.write(filename, recording, fs)
    print(f"Recording saved as {filename}")
    return filename

def transcribe_audio(filepath):
    try:
        with open(filepath, "rb") as audio_file:
            transcription = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                response_format="text"
            )
        return transcription
    except Exception as e:
        print(f"Error during transcription: {e}")
        return ""  

def response(query):
    try:
        completion = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "user", "content": query}
            ],
            max_tokens=100,  
        )
        return completion.choices[0].message.content
    except Exception as e:
        print(f"Error generating response: {e}")
        return "Sorry, I encountered an error."

def TTS(answer, filename="output.mp3"):
    try:
        speech_response = client.audio.speech.create(
            model="tts-1",
            voice="fable",
            input=answer,
        )
        filepath = filename
        with open(filepath, 'wb') as f:
            f.write(speech_response.content)

        # Play the audio and wait for it to finish
        if os.name == 'nt':  
            process = subprocess.Popen(['start', '/wait', filepath], shell=True)
            process.wait() 
        elif os.name == 'posix':  
            process = subprocess.Popen(['afplay', filepath], shell=False) 
            process.wait()
        else:
            print(f"Unsupported OS: {os.name}.  Audio may not play correctly.")
            os.system(f'start {filepath}')

        return filepath #Return file path
    except Exception as e:
        print(f"Error during TTS or playback: {e}")
        return ""

query = ""
TTS("Welcome")  

while "stop" not in query.lower():
    recorded_file = record_audio()
    transcription = transcribe_audio(recorded_file)
    query = transcription.lower()  
    if not query: 
        continue
    time.sleep(1)  
    answer = response(transcription)
    if not answer: 
        continue
    audio_file_path = TTS(answer)  
    if audio_file_path:
        audio_duration = get_mp3_duration(audio_file_path) 
        if audio_duration:
            time.sleep(audio_duration)  
        else:
            time.sleep(3) 
    os.remove(recorded_file)  