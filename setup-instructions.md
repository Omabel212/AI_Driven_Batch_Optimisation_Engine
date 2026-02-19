# AI Batch Optimization Engine - Complete Setup Guide

## 📦 Project Structure

```
batch-optimization-engine/
├── backend/
│   ├── main.py                 # FastAPI backend server
│   ├── plc_integration.py      # PLC communication module
│   └── requirements.txt
├── streamlit/
│   ├── dashboard.py            # Streamlit web dashboard
│   └── requirements.txt
├── cli/
│   ├── batch_cli.py           # Command-line interface
│   └── requirements.txt
├── frontend/                   # React web interface (optional)
│   ├── src/
│   │   └── App.js
│   ├── package.json
│   └── README.md
└── README.md
```

---

## 🚀 Quick Start - All Components

### 1. Backend Server (FastAPI)

**Installation:**
```bash
cd backend/
pip install -r requirements.txt
```

**requirements.txt:**
```
fastapi==0.104.1
uvicorn==0.24.0
websockets==12.0
numpy==1.24.3
pandas==2.0.3
scikit-learn==1.3.0
joblib==1.3.2
pydantic==2.4.2

# PLC Communication (optional - install as needed)
opcua==0.98.13              # For OPC-UA
pymodbus==3.5.4             # For Modbus TCP
python-snap7==1.3           # For Siemens S7
```

**Run:**
```bash
python main.py
```

**Access:**
- API: http://localhost:8000
- Interactive Docs: http://localhost:8000/docs
- WebSocket: ws://localhost:8000/ws/plc

---

### 2. Streamlit Dashboard (Pure Python UI)

**Installation:**
```bash
cd streamlit/
pip install -r requirements.txt
```

**requirements.txt:**
```
streamlit==1.29.0
plotly==5.17.0
pandas==2.0.3
requests==2.31.0
numpy==1.24.3
```

**Run:**
```bash
streamlit run dashboard.py
```

**Access:**
- Dashboard: http://localhost:8501

---

### 3. Command-Line Interface (CLI)

**Installation:**
```bash
cd cli/
pip install -r requirements.txt
```

**requirements.txt:**
```
requests==2.31.0
pandas==2.0.3
tabulate==0.9.0
rich==13.7.0
```

**Usage:**
```bash
# Show PLC status
python batch_cli.py status

# List batch history
python batch_cli.py list -n 20

# Train ML model
python batch_cli.py train

# Get optimization recommendations
python batch_cli.py optimize

# Predict yield
python batch_cli.py predict --temp 175 --flow 35 --pressure 3.5 --time 40

# Live monitoring
python batch_cli.py monitor -d 120
```

---

### 4. React Frontend (Web Interface)

**Installation:**
```bash
cd frontend/
npm install
```

**package.json dependencies:**
```json
{
  "dependencies": {
    "react": "^18.2.0",
    "recharts": "^2.10.0",
    "lucide-react": "^0.263.1"
  }
}
```

**Run:**
```bash
npm start
```

**Access:**
- Web UI: http://localhost:3000

---

## 🔧 PLC Integration Setup

### Option 1: OPC-UA (Siemens, Rockwell, etc.)

```python
from plc_integration import create_plc_client

# Connect to OPC-UA server
plc = create_plc_client(
    "opcua",
    endpoint_url="opc.tcp://192.168.1.100:4840"
)

plc.connect()

# Read current values
temp = plc.read_tag('reactor_temp_pv')
flow = plc.read_tag('flow_rate_pv')

# Write setpoint
plc.write_tag('reactor_temp_sp', 175.0)

plc.disconnect()
```

### Option 2: Modbus TCP

```python
# Connect to Modbus PLC
plc = create_plc_client(
    "modbus",
    host="192.168.1.100",
    port=502,
    unit_id=1
)

plc.connect()
values = plc.read_multiple(['reactor_temp_pv', 'flow_rate_pv'])
plc.disconnect()
```

### Option 3: Siemens S7

```python
# Connect to Siemens S7-1200/1500
plc = create_plc_client(
    "s7",
    ip_address="192.168.1.100",
    rack=0,
    slot=1
)

plc.connect()
temp = plc.read_tag('reactor_temp_pv')
plc.write_tag('reactor_temp_sp', 175.0)
plc.disconnect()
```

---

## 🏃 Running All Components Together

**Terminal 1 - Backend Server:**
```bash
cd backend/
python main.py
```

**Terminal 2 - Streamlit Dashboard:**
```bash
cd streamlit/
streamlit run dashboard.py
```

**Terminal 3 - CLI Monitoring (optional):**
```bash
cd cli/
python batch_cli.py monitor -d 300
```

**Terminal 4 - React Frontend (optional):**
```bash
cd frontend/
npm start
```

---

## 📊 API Endpoints Reference

### Backend API Endpoints:

**GET /api/batches**
- Returns: List of historical batches

**POST /api/batches**
- Body: BatchRecord JSON
- Returns: Success status

**GET /api/plc/current**
- Returns: Current PLC tag values

**POST /api/plc/write**
- Params: tag, value
- Returns: Write confirmation

**POST /api/model/train**
- Returns: Training results with accuracy and feature importance

**GET /api/model/status**
- Returns: Model training status

**POST /api/optimize**
- Body: Current parameters JSON
- Returns: Optimization recommendations

**POST /api/predict**
- Params: temperature, flow_rate, pressure, mixing_time
- Returns: Predicted yield

**WebSocket /ws/plc**
- Streams: Real-time PLC data every 2 seconds

---

## 🔐 Production Deployment

### Docker Deployment

**Dockerfile (Backend):**
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**docker-compose.yml:**
```yaml
version: '3.8'

services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - PLC_IP=192.168.1.100
    restart: always
  
  streamlit:
    build: ./streamlit
    ports:
      - "8501:8501"
    depends_on:
      - backend
    restart: always
```

**Run:**
```bash
docker-compose up -d
```

---

## 🛠️ Customization Guide

### 1. Customize PLC Tag Mapping

Edit `plc_integration.py`:

```python
# For OPC-UA
self.tag_map = {
    'reactor_temp_pv': 'ns=2;s=YourPLC.Reactor.Temperature.PV',
    'reactor_temp_sp': 'ns=2;s=YourPLC.Reactor.Temperature.SP',
    # Add your tags here
}

# For Modbus
self.register_map = {
    'reactor_temp_pv': {'type': 'holding', 'address': 1000, 'count': 2},
    # Add your registers here
}

# For Siemens S7
self.db_map = {
    'reactor_temp_pv': {'db': 1, 'offset': 0},
    # Add your DB addresses here
}
```

### 2. Customize ML Model

Edit `main.py`:

```python
# Change to different model
from sklearn.neural_network import MLPRegressor

self.model = MLPRegressor(
    hidden_layer_sizes=(100, 50),
    activation='relu',
    max_iter=1000
)

# Or use deep learning
import tensorflow as tf
# Build your custom neural network
```

### 3. Add Custom Alarms

Edit `main.py`:

```python
def check_alarms(self, plc_data: Dict) -> List[str]:
    alarms = []
    
    if plc_data['reactor_temp_pv'] > 185:
        alarms.append("HIGH_TEMP_ALARM")
    
    if plc_data['reactor_pressure_pv'] > 4.0:
        alarms.append("HIGH_PRESSURE_ALARM")
    
    return alarms
```

---

## 📈 Performance Optimization

### 1. Database Integration

Add PostgreSQL/TimescaleDB for historical data:

```python
from sqlalchemy import create_engine
import pandas as pd

engine = create_engine('postgresql://user:pass@localhost/batches')
df.to_sql('batch_history', engine, if_exists='append')
```

### 2. Caching

Add Redis for caching:

```python
import redis
r = redis.Redis(host='localhost', port=6379)

# Cache model predictions
r.setex(f"prediction:{params_hash}", 3600, json.dumps(prediction))
```

### 3. Async Processing

Use Celery for background ML training:

```python
from celery import Celery

app = Celery('tasks', broker='redis://localhost:6379')

@app.task
def train_model_async(batch_data):
    # Train model in background
    pass
```

---

## 🧪 Testing

**Run backend tests:**
```bash
pytest backend/tests/
```

**Test PLC connection:**
```bash
python plc_integration.py
```

**Test API endpoints:**
```bash
curl http://localhost:8000/api/plc/current
curl -X POST http://localhost:8000/api/model/train
```

---

## 📚 Additional Resources

- **FastAPI Documentation**: https://fastapi.tiangolo.com
- **Streamlit Documentation**: https://docs.streamlit.io
- **OPC-UA Python**: https://python-opcua.readthedocs.io
- **Pymodbus**: https://pymodbus.readthedocs.io
- **Snap7**: https://python-snap7.readthedocs.io

---

## 🆘 Troubleshooting

**Backend won't start:**
```bash
# Check port availability
lsof -i :8000
# Kill process if needed
kill -9 <PID>
```

**PLC connection fails:**
- Verify IP address and port
- Check firewall settings
- Ensure PLC has OPC-UA/Modbus enabled
- Test with industrial tools (KEPServerEX, etc.)

**Model training fails:**
- Ensure at least 10 batches in history
- Check data quality (no NaN values)
- Verify parameter ranges are reasonable

---

## 📝 License & Support

This is a demonstration system for Juliet's AI-driven batch optimization research. For production deployment, ensure proper validation, safety interlocks, and compliance with industry standards (ISA-88, ISA-95).

For questions or support, contact your process automation team.
