const weatherForm = document.getElementById('weather-form');
const monitoringSection = document.getElementById('monitoring-section');
const statusElement = document.getElementById('status');
const alertBox = document.getElementById('alert-box');
const alertMessage = document.getElementById('alert-message');
const progressFill = document.getElementById('progress-fill');
const progressText = document.getElementById('progress-text');
const currentReading = document.getElementById('current-reading');
const currentLocation = document.getElementById('current-location');
const monitoringTime = document.getElementById('monitoring-time');

let statusInterval;

// Format date for display
function formatDate(dateStr) {
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'long',
        day: 'numeric'
    });
}

// Format time for display
function formatTime(timeStr) {
    const [hours, minutes] = timeStr.split(':');
    return `${hours}:${minutes}`;
}

// Update progress display
function updateProgress(progress) {
    progressFill.style.width = `${progress}%`;
    progressText.textContent = `${Math.round(progress)}%`;
}

// Display current reading
function displayCurrentReading(reading) {
    if (!reading) return;

    currentReading.innerHTML = `
        <div class="reading-card">
            <div class="reading-item">
                <div class="reading-value">${reading.rainfall} mm</div>
                <div class="reading-label">Rainfall</div>
            </div>
            <div class="reading-item">
                <div class="reading-value">${reading.temperature}°C</div>
                <div class="reading-label">Temperature</div>
            </div>
            <div class="reading-item">
                <div class="reading-value">${reading.humidity}%</div>
                <div class="reading-label">Humidity</div>
            </div>
            <div class="reading-item">
                <div class="reading-value">${reading.wind_speed} km/h</div>
                <div class="reading-label">Wind Speed</div>
            </div>
        </div>
    `;
}

// Show alert
function showAlert(message) {
    alertMessage.textContent = message;
    alertBox.classList.remove('hidden');
    
    // Add visual and sound effects for alert
    document.body.style.animation = 'pulse 0.5s 3';
    setTimeout(() => {
        document.body.style.animation = '';
    }, 1500);
}

// Start monitoring status updates
function startStatusUpdates() {
    statusInterval = setInterval(async () => {
        try {
            const response = await fetch('/get_status');
            const data = await response.json();
            
            updateProgress(data.progress);
            
            if (data.current_reading) {
                displayCurrentReading(data.current_reading);
            }
            
            if (data.alert && !alertBox.classList.contains('hidden') === false) {
                showAlert(data.alert);
            }
            
            if (data.monitoring_complete) {
                clearInterval(statusInterval);
                document.getElementById('view-dashboard-btn').disabled = false;
                document.getElementById('new-session-btn').style.display = 'block';
                document.getElementById('stop-btn').style.display = 'none';
            }
            
        } catch (error) {
            console.error('Error fetching status:', error);
        }
    }, 1000);
}

// Form submission
weatherForm.addEventListener('submit', async function(e) {
    e.preventDefault();
    
    const location = document.getElementById('location').value;
    const date = document.getElementById('date').value;
    const time = document.getElementById('time').value;
    
    const monitorBtn = document.getElementById('monitor-btn');
    const btnText = monitorBtn.querySelector('.btn-text');
    const btnLoading = monitorBtn.querySelector('.btn-loading');
    
    // Show loading state
    btnText.style.display = 'none';
    btnLoading.style.display = 'flex';
    monitorBtn.disabled = true;
    
    try {
        const response = await fetch('/start_monitoring', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                location: location,
                date: date,
                time: time
            })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            // Show monitoring section
            monitoringSection.style.display = 'block';
            currentLocation.textContent = location;
            monitoringTime.textContent = `${formatDate(date)} at ${formatTime(time)}`;
            
            // Scroll to monitoring section
            monitoringSection.scrollIntoView({ behavior: 'smooth' });
            
            // Start status updates
            startStatusUpdates();
        } else {
            alert('Error: ' + data.error);
        }
    } catch (error) {
        console.error('Error:', error);
        alert('An error occurred while starting monitoring');
    } finally {
        // Reset button state
        btnText.style.display = 'flex';
        btnLoading.style.display = 'none';
        monitorBtn.disabled = false;
    }
});

// Stop monitoring
document.getElementById('stop-btn').addEventListener('click', async function() {
    try {
        await fetch('/stop_monitoring', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        clearInterval(statusInterval);
        this.style.display = 'none';
        document.getElementById('new-session-btn').style.display = 'block';
    } catch (error) {
        console.error('Error stopping monitoring:', error);
    }
});

// View dashboard
document.getElementById('view-dashboard-btn').addEventListener('click', function() {
    window.location.href = '/dashboard';
});

// New session
document.getElementById('new-session-btn').addEventListener('click', function() {
    fetch('/clear_session', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        }
    }).then(() => {
        monitoringSection.style.display = 'none';
        weatherForm.reset();
        alertBox.classList.add('hidden');
        currentReading.innerHTML = '<div class="reading-placeholder"><p>Waiting for first reading...</p></div>';
        updateProgress(0);
        window.scrollTo({ top: 0, behavior: 'smooth' });
    });
});

// Set minimum date to today
const dateInput = document.getElementById('date');
const today = new Date().toISOString().split('T')[0];
dateInput.min = today;