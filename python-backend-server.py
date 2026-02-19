"""
AI Batch Optimization Engine - Python Backend
FastAPI server for PLC communication, ML training, and real-time data streaming
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional
import asyncio
import numpy as np
import pandas as pd
from datetime import datetime
import json
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
import joblib

app = FastAPI(title="Batch Optimization Engine API")

# CORS middleware for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data models
class PLCData(BaseModel):
    timestamp: str
    reactor_temp_pv: float
    reactor_temp_sp: float
    reactor_pressure_pv: float
    reactor_pressure_sp: float
    reactor_level_pv: float
    flow_rate_pv: float
    flow_rate_sp: float
    agitator_speed: float
    batch_phase: str
    batch_progress: float

class BatchRecord(BaseModel):
    id: str
    start_time: str
    end_time: str
    temperature: float
    flow_rate: float
    pressure: float
    mixing_time: float
    yield_value: float
    consistency: float
    quality: str

class OptimizationRecommendation(BaseModel):
    parameter: str
    current: float
    recommended: float
    adjustment: float
    priority: str
    impact: str

# Global storage
batch_history: List[BatchRecord] = []
ml_model = None
scaler = None
active_connections: List[WebSocket] = []

# PLC Communication Simulator (Replace with actual OPC-UA/Modbus client)
class PLCSimulator:
    def __init__(self):
        self.current_phase = "Charging"
        self.progress = 0.0
        self.base_temp = 175.0
        self.base_flow = 35.0
        self.base_pressure = 3.5
        
    def read_tags(self) -> Dict:
        """Simulate reading PLC tags. Replace with actual OPC-UA/Modbus reads"""
        self.progress += np.random.uniform(0.5, 2.0)
        if self.progress > 100:
            self.progress = 0
            
        # Update phase based on progress
        if self.progress < 20:
            self.current_phase = "Charging"
        elif self.progress < 40:
            self.current_phase = "Heating"
        elif self.progress < 70:
            self.current_phase = "Mixing"
        elif self.progress < 90:
            self.current_phase = "Reaction"
        else:
            self.current_phase = "Cooling"
        
        return {
            "timestamp": datetime.now().isoformat(),
            "reactor_temp_pv": self.base_temp + np.random.uniform(-3, 3),
            "reactor_temp_sp": 175.0,
            "reactor_pressure_pv": self.base_pressure + np.random.uniform(-0.3, 0.3),
            "reactor_pressure_sp": 3.5,
            "reactor_level_pv": 75.0 + np.random.uniform(-5, 5),
            "flow_rate_pv": self.base_flow + np.random.uniform(-2, 2),
            "flow_rate_sp": 35.0,
            "agitator_speed": 300.0 + np.random.uniform(-10, 10),
            "batch_phase": self.current_phase,
            "batch_progress": min(100, self.progress)
        }
    
    def write_setpoint(self, tag: str, value: float):
        """Write setpoint to PLC. Replace with actual PLC write"""
        if tag == "reactor_temp_sp":
            self.base_temp = value
        elif tag == "flow_rate_sp":
            self.base_flow = value
        elif tag == "reactor_pressure_sp":
            self.base_pressure = value
        print(f"PLC Write: {tag} = {value}")

plc = PLCSimulator()

# Machine Learning Model
class BatchOptimizationML:
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.feature_names = ['temperature', 'flow_rate', 'pressure', 'mixing_time']
        self.is_trained = False
        
    def train(self, batch_data: List[BatchRecord]):
        """Train ML model on historical batch data"""
        if len(batch_data) < 10:
            raise ValueError("Need at least 10 batches to train model")
        
        # Prepare training data
        X = np.array([[b.temperature, b.flow_rate, b.pressure, b.mixing_time] 
                      for b in batch_data])
        y = np.array([b.yield_value for b in batch_data])
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Train Random Forest model
        self.model = RandomForestRegressor(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            n_jobs=-1
        )
        self.model.fit(X_scaled, y)
        self.is_trained = True
        
        return {
            "accuracy": self.model.score(X_scaled, y),
            "feature_importance": dict(zip(self.feature_names, 
                                          self.model.feature_importances_)),
            "optimal_ranges": self._calculate_optimal_ranges(batch_data)
        }
    
    def _calculate_optimal_ranges(self, batch_data: List[BatchRecord]) -> Dict:
        """Calculate optimal parameter ranges based on top performing batches"""
        df = pd.DataFrame([b.dict() for b in batch_data])
        top_batches = df.nlargest(int(len(df) * 0.2), 'yield_value')
        
        return {
            "temperature": {
                "min": float(top_batches['temperature'].min()),
                "max": float(top_batches['temperature'].max()),
                "optimal": float(top_batches['temperature'].mean())
            },
            "flow_rate": {
                "min": float(top_batches['flow_rate'].min()),
                "max": float(top_batches['flow_rate'].max()),
                "optimal": float(top_batches['flow_rate'].mean())
            },
            "pressure": {
                "min": float(top_batches['pressure'].min()),
                "max": float(top_batches['pressure'].max()),
                "optimal": float(top_batches['pressure'].mean())
            },
            "mixing_time": {
                "min": float(top_batches['mixing_time'].min()),
                "max": float(top_batches['mixing_time'].max()),
                "optimal": float(top_batches['mixing_time'].mean())
            }
        }
    
    def predict(self, temperature: float, flow_rate: float, 
                pressure: float, mixing_time: float) -> Dict:
        """Predict yield for given parameters"""
        if not self.is_trained:
            raise ValueError("Model not trained yet")
        
        X = np.array([[temperature, flow_rate, pressure, mixing_time]])
        X_scaled = self.scaler.transform(X)
        
        prediction = self.model.predict(X_scaled)[0]
        
        return {
            "predicted_yield": float(prediction),
            "confidence": 0.92  # Could calculate actual confidence intervals
        }
    
    def generate_recommendations(self, current_params: Dict, 
                                optimal_ranges: Dict) -> List[OptimizationRecommendation]:
        """Generate optimization recommendations"""
        recommendations = []
        
        param_map = {
            'temperature': ('Temperature', '°C', 2.0, 'High'),
            'flow_rate': ('Flow Rate', 'L/min', 2.0, 'Medium'),
            'pressure': ('Pressure', 'bar', 0.3, 'Medium')
        }
        
        for param, (display_name, unit, threshold, priority) in param_map.items():
            if param not in current_params or param not in optimal_ranges:
                continue
                
            current = current_params[param]
            optimal = optimal_ranges[param]['optimal']
            
            if abs(current - optimal) > threshold:
                adjustment = optimal - current
                impact = abs(adjustment) / current * 3.0  # Simplified impact calculation
                
                recommendations.append(OptimizationRecommendation(
                    parameter=display_name,
                    current=current,
                    recommended=optimal,
                    adjustment=adjustment,
                    priority=priority,
                    impact=f"+{impact:.1f}% yield"
                ))
        
        return recommendations

ml_engine = BatchOptimizationML()

# Generate initial historical data
def generate_historical_batches(count: int = 50):
    """Generate synthetic historical batch data"""
    batches = []
    for i in range(count):
        temp = 170 + np.random.uniform(0, 15)
        flow = 30 + np.random.uniform(0, 15)
        pressure = 3.0 + np.random.uniform(0, 1.5)
        mix_time = 35 + np.random.uniform(0, 15)
        
        # Calculate yield based on proximity to optimal values
        temp_factor = 1 - abs(temp - 175) / 100
        flow_factor = 1 - abs(flow - 35) / 50
        pressure_factor = 1 - abs(pressure - 3.5) / 5
        
        yield_val = max(0.75, min(0.98, 
            0.80 + 0.15 * (temp_factor + flow_factor + pressure_factor) / 3 
            + np.random.uniform(-0.04, 0.04)))
        
        consistency = max(0.80, min(0.98,
            0.85 + 0.12 * (temp_factor + flow_factor + pressure_factor) / 3 
            + np.random.uniform(-0.03, 0.03)))
        
        quality = "Excellent" if yield_val > 0.90 and consistency > 0.92 else \
                  "Good" if yield_val > 0.85 and consistency > 0.88 else "Acceptable"
        
        batch = BatchRecord(
            id=f"BATCH_{i+1:04d}",
            start_time=(datetime.now()).isoformat(),
            end_time=(datetime.now()).isoformat(),
            temperature=round(temp, 2),
            flow_rate=round(flow, 2),
            pressure=round(pressure, 2),
            mixing_time=round(mix_time, 2),
            yield_value=round(yield_val, 4),
            consistency=round(consistency, 4),
            quality=quality
        )
        batches.append(batch)
    
    return batches

# Initialize with historical data
batch_history = generate_historical_batches(50)

# API Endpoints
@app.get("/")
async def root():
    return {"message": "AI Batch Optimization Engine API", "version": "1.0.0"}

@app.get("/api/batches", response_model=List[BatchRecord])
async def get_batch_history():
    """Get historical batch data"""
    return batch_history

@app.post("/api/batches")
async def add_batch(batch: BatchRecord):
    """Add new batch to history"""
    batch_history.insert(0, batch)
    return {"status": "success", "batch_id": batch.id}

@app.get("/api/plc/current")
async def get_current_plc_data():
    """Get current PLC data"""
    return plc.read_tags()

@app.post("/api/plc/write")
async def write_plc_setpoint(tag: str, value: float):
    """Write setpoint to PLC"""
    plc.write_setpoint(tag, value)
    return {"status": "success", "tag": tag, "value": value}

@app.post("/api/model/train")
async def train_model():
    """Train ML model on batch history"""
    try:
        results = ml_engine.train(batch_history)
        return {
            "status": "success",
            "message": "Model trained successfully",
            "results": results
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/api/model/status")
async def get_model_status():
    """Get ML model status"""
    return {
        "is_trained": ml_engine.is_trained,
        "training_samples": len(batch_history)
    }

@app.post("/api/optimize")
async def get_optimization_recommendations(current_params: Dict):
    """Get optimization recommendations based on current parameters"""
    if not ml_engine.is_trained:
        return {"status": "error", "message": "Model not trained"}
    
    # Get optimal ranges from last training
    results = ml_engine.train(batch_history)
    optimal_ranges = results['optimal_ranges']
    
    recommendations = ml_engine.generate_recommendations(current_params, optimal_ranges)
    
    return {
        "status": "success",
        "recommendations": [r.dict() for r in recommendations],
        "optimal_ranges": optimal_ranges
    }

@app.post("/api/predict")
async def predict_yield(temperature: float, flow_rate: float, 
                       pressure: float, mixing_time: float):
    """Predict yield for given parameters"""
    try:
        prediction = ml_engine.predict(temperature, flow_rate, pressure, mixing_time)
        return {"status": "success", "prediction": prediction}
    except Exception as e:
        return {"status": "error", "message": str(e)}

# WebSocket for real-time data streaming
@app.websocket("/ws/plc")
async def websocket_plc_data(websocket: WebSocket):
    """WebSocket endpoint for streaming real-time PLC data"""
    await websocket.accept()
    active_connections.append(websocket)
    
    try:
        while True:
            # Read PLC data
            plc_data = plc.read_tags()
            
            # Send to all connected clients
            await websocket.send_json(plc_data)
            
            # Wait 2 seconds before next update
            await asyncio.sleep(2)
            
    except WebSocketDisconnect:
        active_connections.remove(websocket)
        print("WebSocket client disconnected")

if __name__ == "__main__":
    import uvicorn
    print("Starting AI Batch Optimization Engine Backend Server...")
    print("API Documentation: http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000)
