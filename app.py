from flask import Flask, render_template, request, jsonify, session
from twilio.rest import Client
from datetime import datetime, timedelta
import random
import time
import threading
import os
from functools import wraps

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Change this in production

# Twilio credentials (replace with your actual credentials)
account_sid = 'AC7d6c14cda827ceb1a2919415569b7aca'
auth_token = 'b09c44c2b89ebc40e33a0b0fd0615f8e'
twilio_number = '+17192122299'

# List of multiple recipients
target_numbers = ['+919877958355']

# Initialize Twilio client
client = Client(account_sid, auth_token)

# Cloudburst threshold in mm of rainfall
CLOUDBURST_THRESHOLD = 100

# Store monitoring sessions
monitoring_sessions = {}

def generate_session_id():
    return str(random.randint(100000, 999999))

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'session_id' not in session or session['session_id'] not in monitoring_sessions:
            return render_template('index.html')
        return f(*args, **kwargs)
    return decorated_function

# Generate dummy weather data
def generate_dummy_data(location, date_str, time_str, session_id):
    try:
        base_time = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
    except ValueError:
        return []

    # Use session_id as seed for consistent data
    random.seed(hash(session_id))
    
    dataset = []
    for i in range(5):
        timestamp = (base_time + timedelta(minutes=10 * i)).strftime("%Y-%m-%d %H:%M:%S")
        rainfall = random.randint(10, 150)
        temperature = random.randint(15, 35)
        humidity = random.randint(40, 90)
        wind_speed = random.randint(0, 25)
        
        dataset.append({
            "location": location,
            "timestamp": timestamp,
            "rainfall": rainfall,
            "temperature": temperature,
            "humidity": humidity,
            "wind_speed": wind_speed,
            "reading_number": i + 1
        })
    return dataset

# Send SMS alert
def send_sms_alert(message):
    for number in target_numbers:
        try:
            sms = client.messages.create(
                body=message,
                from_=twilio_number,
                to=number
            )
            print(f"Alert sent to {number}: SID {sms.sid}")
            return True
        except Exception as e:
            print(f"Failed to send to {number}: {str(e)}")
    return False

# Send voice call alert
def send_voice_alert(audio_url):
    for number in target_numbers:
        try:
            call = client.calls.create(
                twiml=f'<Response><Play>{audio_url}</Play></Response>',
                to=number,
                from_=twilio_number
            )
            print(f"Voice alert sent to {number}: SID {call.sid}")
            return True
        except Exception as e:
            print(f"Failed to call {number}: {str(e)}")
    return False

# Monitoring thread function
def monitor_weather_thread(session_id, location, date_str, time_str):
    session_data = monitoring_sessions[session_id]
    audio_url = "https://github.com/Vijeta20023/emergency-audio/raw/refs/heads/main/alarm.mp3"
    
    weather_data = generate_dummy_data(location, date_str, time_str, session_id)
    session_data['weather_data'] = weather_data
    
    alert_triggered = False
    
    for data in weather_data:
        if session_data.get('stop_monitoring', False):
            break
            
        rainfall = data["rainfall"]
        session_data['current_reading'] = data
        session_data['readings_completed'] = data['reading_number']
        
        # Update progress
        session_data['progress'] = (data['reading_number'] / 5) * 100
        
        if rainfall >= CLOUDBURST_THRESHOLD and not alert_triggered:
            alert_message = f"ALERT: Cloudburst risk in {location} at {data['timestamp']}!\nRainfall: {rainfall} mm. Stay safe."
            session_data['alert'] = alert_message
            session_data['alert_triggered'] = True
            alert_triggered = True
            
            # Send alerts
            send_sms_alert(alert_message)
            send_voice_alert(audio_url)
        
        time.sleep(3)  # Simulate time between readings
    
    session_data['monitoring_complete'] = True
    session_data['progress'] = 100

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/start_monitoring', methods=['POST'])
def start_monitoring():
    location = request.json.get('location')
    date_str = request.json.get('date')
    time_str = request.json.get('time')
    
    if not all([location, date_str, time_str]):
        return jsonify({'error': 'All fields are required'}), 400
    
    session_id = generate_session_id()
    session['session_id'] = session_id
    
    # Initialize session data
    monitoring_sessions[session_id] = {
        'location': location,
        'date': date_str,
        'time': time_str,
        'started_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'monitoring_complete': False,
        'alert_triggered': False,
        'readings_completed': 0,
        'progress': 0,
        'stop_monitoring': False,
        'weather_data': [],
        'current_reading': None,
        'alert': None
    }
    
    # Start monitoring in background thread
    thread = threading.Thread(
        target=monitor_weather_thread,
        args=(session_id, location, date_str, time_str)
    )
    thread.daemon = True
    thread.start()
    
    return jsonify({
        'session_id': session_id,
        'message': 'Monitoring started successfully'
    })

@app.route('/get_status')
@login_required
def get_status():
    session_id = session['session_id']
    session_data = monitoring_sessions.get(session_id, {})
    
    return jsonify({
        'monitoring_complete': session_data.get('monitoring_complete', False),
        'alert_triggered': session_data.get('alert_triggered', False),
        'readings_completed': session_data.get('readings_completed', 0),
        'progress': session_data.get('progress', 0),
        'current_reading': session_data.get('current_reading'),
        'alert': session_data.get('alert'),
        'weather_data': session_data.get('weather_data', []),
        'location': session_data.get('location'),
        'started_at': session_data.get('started_at')
    })

@app.route('/stop_monitoring', methods=['POST'])
@login_required
def stop_monitoring():
    session_id = session['session_id']
    if session_id in monitoring_sessions:
        monitoring_sessions[session_id]['stop_monitoring'] = True
    
    return jsonify({'message': 'Monitoring stopped'})

@app.route('/dashboard')
@login_required
def dashboard():
    session_id = session['session_id']
    session_data = monitoring_sessions.get(session_id, {})
    
    return render_template('dashboard.html', 
                         session_data=session_data,
                         threshold=CLOUDBURST_THRESHOLD)

@app.route('/clear_session', methods=['POST'])
def clear_session():
    session_id = session.get('session_id')
    if session_id in monitoring_sessions:
        del monitoring_sessions[session_id]
    session.clear()
    return jsonify({'message': 'Session cleared'})

@app.route('/get_weather_data')
@login_required
def get_weather_data():
    session_id = session['session_id']
    session_data = monitoring_sessions.get(session_id, {})
    
    return jsonify({
        'weather_data': session_data.get('weather_data', []),
        'monitoring_complete': session_data.get('monitoring_complete', False),
        'alert': session_data.get('alert')
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)