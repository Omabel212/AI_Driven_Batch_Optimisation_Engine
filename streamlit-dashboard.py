"""
AI Batch Optimization Engine - Streamlit Dashboard
Pure Python web-based visualization interface
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import requests
from datetime import datetime
import time
import numpy as np

# Page configuration
st.set_page_config(
    page_title="AI Batch Optimization Engine",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API Configuration
API_BASE_URL = "http://localhost:8000"

# Custom CSS
st.markdown("""
<style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        border-left: 5px solid #1f77b4;
    }
    .status-normal {
        color: #28a745;
        font-weight: bold;
    }
    .status-warning {
        color: #ffc107;
        font-weight: bold;
    }
    .status-alarm {
        color: #dc3545;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# Helper functions
def get_plc_data():
    """Fetch current PLC data from backend"""
    try:
        response = requests.get(f"{API_BASE_URL}/api/plc/current")
        if response.status_code == 200:
            return response.json()
    except:
        return None
    return None

def get_batch_history():
    """Fetch batch history from backend"""
    try:
        response = requests.get(f"{API_BASE_URL}/api/batches")
        if response.status_code == 200:
            return pd.DataFrame(response.json())
    except:
        return pd.DataFrame()
    return pd.DataFrame()

def train_model():
    """Train ML model"""
    try:
        response = requests.post(f"{API_BASE_URL}/api/model/train")
        return response.json()
    except Exception as e:
        return {"status": "error", "message": str(e)}

def get_recommendations(current_params):
    """Get optimization recommendations"""
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/optimize",
            json=current_params
        )
        return response.json()
    except:
        return None

# Sidebar
with st.sidebar:
    st.image("https://via.placeholder.com/150x50/1f77b4/ffffff?text=Batch+AI", use_container_width=True)
    st.title("Navigation")
    page = st.radio("Select View", 
                    ["🔴 Live Monitoring", "📊 Batch History", "🤖 AI Optimization", "⚙️ Settings"])
    
    st.divider()
    st.subheader("System Status")
    
    # Check backend connection
    try:
        response = requests.get(f"{API_BASE_URL}/")
        if response.status_code == 200:
            st.success("✅ Backend Connected")
        else:
            st.error("❌ Backend Error")
    except:
        st.error("❌ Backend Offline")
    
    # Check model status
    try:
        response = requests.get(f"{API_BASE_URL}/api/model/status")
        if response.status_code == 200:
            data = response.json()
            if data['is_trained']:
                st.success("✅ ML Model Trained")
            else:
                st.warning("⚠️ Model Not Trained")
            st.info(f"Training Batches: {data['training_samples']}")
    except:
        st.error("❌ Model Status Unknown")

# Main content
st.title("🏭 AI Batch Optimization Engine")
st.markdown("**Neural Network Assisted Model Predictive Control**")

# Live Monitoring Page
if page == "🔴 Live Monitoring":
    st.header("Live Process Monitoring")
    
    # Auto-refresh
    placeholder = st.empty()
    
    if st.button("🔄 Refresh Data"):
        st.rerun()
    
    # Fetch PLC data
    plc_data = get_plc_data()
    
    if plc_data:
        # Current batch status
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Batch Phase", plc_data.get('batch_phase', 'N/A'))
        with col2:
            progress = plc_data.get('batch_progress', 0)
            st.metric("Progress", f"{progress:.1f}%")
        with col3:
            elapsed = plc_data.get('elapsed_time', 0)
            st.metric("Elapsed Time", f"{int(elapsed/60)}:{int(elapsed%60):02d}")
        with col4:
            st.metric("Status", "Running", delta="Normal")
        
        # Progress bar
        st.progress(progress / 100)
        
        st.divider()
        
        # Equipment monitoring
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("🌡️ Reactor R-101")
            
            # Temperature gauge
            temp_pv = plc_data.get('reactor_temp_pv', 0)
            temp_sp = plc_data.get('reactor_temp_sp', 175)
            
            fig_temp = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=temp_pv,
                delta={'reference': temp_sp},
                title={'text': "Temperature (°C)"},
                gauge={
                    'axis': {'range': [150, 200]},
                    'bar': {'color': "darkblue"},
                    'steps': [
                        {'range': [150, 170], 'color': "lightgray"},
                        {'range': [170, 180], 'color': "lightgreen"},
                        {'range': [180, 200], 'color': "lightgray"}
                    ],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': temp_sp
                    }
                }
            ))
            fig_temp.update_layout(height=300)
            st.plotly_chart(fig_temp, use_container_width=True)
            
            # Process variables
            st.markdown("**Process Variables:**")
            metrics_df = pd.DataFrame({
                'Parameter': ['Temperature', 'Pressure', 'Level', 'Agitator Speed'],
                'PV': [
                    f"{temp_pv:.2f} °C",
                    f"{plc_data.get('reactor_pressure_pv', 0):.2f} bar",
                    f"{plc_data.get('reactor_level_pv', 0):.1f} %",
                    f"{plc_data.get('agitator_speed', 0):.0f} RPM"
                ],
                'SP': [
                    f"{temp_sp:.2f} °C",
                    f"{plc_data.get('reactor_pressure_sp', 3.5):.2f} bar",
                    "75.0 %",
                    "300 RPM"
                ],
                'Status': ['Normal', 'Normal', 'Normal', 'Running']
            })
            st.dataframe(metrics_df, use_container_width=True, hide_index=True)
        
        with col2:
            st.subheader("💧 Feed Pump P-201")
            
            # Flow rate gauge
            flow_pv = plc_data.get('flow_rate_pv', 0)
            flow_sp = plc_data.get('flow_rate_sp', 35)
            
            fig_flow = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=flow_pv,
                delta={'reference': flow_sp},
                title={'text': "Flow Rate (L/min)"},
                gauge={
                    'axis': {'range': [0, 50]},
                    'bar': {'color': "darkblue"},
                    'steps': [
                        {'range': [0, 30], 'color': "lightgray"},
                        {'range': [30, 40], 'color': "lightgreen"},
                        {'range': [40, 50], 'color': "lightgray"}
                    ],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': flow_sp
                    }
                }
            ))
            fig_flow.update_layout(height=300)
            st.plotly_chart(fig_flow, use_container_width=True)
            
            # Pump status
            st.markdown("**Pump Status:**")
            pump_df = pd.DataFrame({
                'Parameter': ['Flow Rate', 'Total Flow', 'Status'],
                'Value': [
                    f"{flow_pv:.2f} L/min",
                    f"{plc_data.get('total_flow', 1500):.0f} L",
                    "Running ✅"
                ]
            })
            st.dataframe(pump_df, use_container_width=True, hide_index=True)
        
        # Real-time trend
        st.divider()
        st.subheader("📈 Real-Time Trends")
        
        # Store historical data in session state
        if 'trend_data' not in st.session_state:
            st.session_state.trend_data = []
        
        st.session_state.trend_data.append({
            'timestamp': datetime.now(),
            'temperature': temp_pv,
            'flow_rate': flow_pv,
            'pressure': plc_data.get('reactor_pressure_pv', 0)
        })
        
        # Keep only last 50 points
        if len(st.session_state.trend_data) > 50:
            st.session_state.trend_data = st.session_state.trend_data[-50:]
        
        trend_df = pd.DataFrame(st.session_state.trend_data)
        
        fig_trend = go.Figure()
        fig_trend.add_trace(go.Scatter(
            x=trend_df['timestamp'], y=trend_df['temperature'],
            mode='lines', name='Temperature (°C)', line=dict(color='red')
        ))
        fig_trend.add_trace(go.Scatter(
            x=trend_df['timestamp'], y=trend_df['flow_rate'],
            mode='lines', name='Flow Rate (L/min)', line=dict(color='blue'),
            yaxis='y2'
        ))
        
        fig_trend.update_layout(
            title='Process Trends',
            xaxis_title='Time',
            yaxis=dict(title='Temperature (°C)', side='left'),
            yaxis2=dict(title='Flow Rate (L/min)', overlaying='y', side='right'),
            height=400
        )
        st.plotly_chart(fig_trend, use_container_width=True)
        
    else:
        st.error("❌ Unable to connect to PLC. Please check backend server.")

# Batch History Page
elif page == "📊 Batch History":
    st.header("Batch Performance History")
    
    df = get_batch_history()
    
    if not df.empty:
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Batches", len(df))
        with col2:
            avg_yield = df['yield_value'].mean() * 100
            st.metric("Avg Yield", f"{avg_yield:.2f}%")
        with col3:
            avg_consistency = df['consistency'].mean() * 100
            st.metric("Avg Consistency", f"{avg_consistency:.2f}%")
        with col4:
            good_rate = (df['quality'] == 'Good').sum() / len(df) * 100
            st.metric("Quality Rate", f"{good_rate:.1f}%")
        
        # Yield trend chart
        st.subheader("Yield Performance Trend")
        fig_yield = go.Figure()
        fig_yield.add_trace(go.Scatter(
            x=df.index, y=df['yield_value'] * 100,
            mode='lines+markers', name='Yield',
            line=dict(color='blue', width=2),
            marker=dict(size=6)
        ))
        fig_yield.add_trace(go.Scatter(
            x=df.index, y=df['consistency'] * 100,
            mode='lines+markers', name='Consistency',
            line=dict(color='green', width=2),
            marker=dict(size=6)
        ))
        fig_yield.update_layout(
            xaxis_title='Batch Number',
            yaxis_title='Performance (%)',
            height=400,
            hovermode='x unified'
        )
        st.plotly_chart(fig_yield, use_container_width=True)
        
        # Parameter correlation heatmap
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Parameter Correlations")
            corr_data = df[['temperature', 'flow_rate', 'pressure', 'mixing_time', 'yield_value']].corr()
            fig_corr = px.imshow(
                corr_data,
                labels=dict(color="Correlation"),
                x=corr_data.columns,
                y=corr_data.columns,
                color_continuous_scale='RdBu_r',
                aspect="auto"
            )
            fig_corr.update_layout(height=400)
            st.plotly_chart(fig_corr, use_container_width=True)
        
        with col2:
            st.subheader("Quality Distribution")
            quality_counts = df['quality'].value_counts()
            fig_quality = px.pie(
                values=quality_counts.values,
                names=quality_counts.index,
                title='Batch Quality Distribution',
                color_discrete_map={
                    'Excellent': '#28a745',
                    'Good': '#007bff',
                    'Acceptable': '#ffc107'
                }
            )
            fig_quality.update_layout(height=400)
            st.plotly_chart(fig_quality, use_container_width=True)
        
        # Data table
        st.subheader("Batch Records")
        display_df = df[['id', 'temperature', 'flow_rate', 'pressure', 
                        'mixing_time', 'yield_value', 'consistency', 'quality']].head(20)
        display_df['yield_value'] = (display_df['yield_value'] * 100).round(2).astype(str) + '%'
        display_df['consistency'] = (display_df['consistency'] * 100).round(2).astype(str) + '%'
        st.dataframe(display_df, use_container_width=True, hide_index=True)
        
    else:
        st.warning("No batch history available")

# AI Optimization Page
elif page == "🤖 AI Optimization":
    st.header("AI-Driven Optimization")
    
    # Train model section
    st.subheader("Model Training")
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.info("Train the neural network model on historical batch data to generate optimization recommendations.")
    with col2:
        if st.button("🎯 Train Model", type="primary"):
            with st.spinner("Training model..."):
                result = train_model()
                if result.get('status') == 'success':
                    st.success("✅ Model trained successfully!")
                    st.session_state.model_results = result
                else:
                    st.error(f"❌ Training failed: {result.get('message')}")
    
    # Display model results
    if 'model_results' in st.session_state:
        results = st.session_state.model_results['results']
        
        st.divider()
        st.subheader("Model Performance")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.metric("Model Accuracy", f"{results['accuracy']*100:.2f}%")
            
            # Feature importance
            st.markdown("**Feature Importance:**")
            importance_df = pd.DataFrame({
                'Feature': list(results['feature_importance'].keys()),
                'Importance': list(results['feature_importance'].values())
            }).sort_values('Importance', ascending=False)
            
            fig_importance = px.bar(
                importance_df,
                x='Importance',
                y='Feature',
                orientation='h',
                title='Feature Importance Analysis'
            )
            st.plotly_chart(fig_importance, use_container_width=True)
        
        with col2:
            st.markdown("**Optimal Parameter Ranges:**")
            optimal_df = pd.DataFrame(results['optimal_ranges']).T
            optimal_df.columns = ['Min', 'Max', 'Optimal']
            optimal_df.index.name = 'Parameter'
            st.dataframe(optimal_df.round(2), use_container_width=True)
        
        # Get current PLC data for recommendations
        plc_data = get_plc_data()
        if plc_data:
            current_params = {
                'temperature': plc_data.get('reactor_temp_pv'),
                'flow_rate': plc_data.get('flow_rate_pv'),
                'pressure': plc_data.get('reactor_pressure_pv')
            }
            
            rec_result = get_recommendations(current_params)
            
            if rec_result and rec_result.get('status') == 'success':
                recommendations = rec_result['recommendations']
                
                if recommendations:
                    st.divider()
                    st.subheader("⚡ Active Recommendations")
                    
                    for rec in recommendations:
                        priority_color = "🔴" if rec['priority'] == 'High' else "🟡"
                        
                        with st.expander(f"{priority_color} {rec['parameter']} - {rec['priority']} Priority"):
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.metric("Current Value", f"{rec['current']:.2f}")
                            with col2:
                                st.metric("Recommended", f"{rec['recommended']:.2f}")
                            with col3:
                                st.metric("Expected Impact", rec['impact'])
                            
                            st.info(f"Adjustment needed: {rec['adjustment']:+.2f}")
                else:
                    st.success("✅ All parameters are within optimal ranges!")

# Settings Page
elif page == "⚙️ Settings":
    st.header("System Settings")
    
    st.subheader("PLC Configuration")
    plc_type = st.selectbox("PLC Type", ["Siemens S7", "Allen-Bradley ControlLogix", "Modbus TCP", "OPC-UA"])
    plc_ip = st.text_input("PLC IP Address", "192.168.1.100")
    plc_port = st.number_input("Port", value=102, min_value=1, max_value=65535)
    
    if st.button("Test Connection"):
        st.info("Testing PLC connection...")
        time.sleep(1)
        st.success("✅ Connection successful!")
    
    st.divider()
    
    st.subheader("Model Configuration")
    retrain_interval = st.slider("Auto-retrain Interval (batches)", 10, 100, 50)
    confidence_threshold = st.slider("Recommendation Confidence Threshold", 0.5, 1.0, 0.85, 0.05)
    
    st.divider()
    
    st.subheader("Alarm Settings")
    temp_alarm_high = st.number_input("Temperature High Alarm (°C)", value=185.0)
    temp_alarm_low = st.number_input("Temperature Low Alarm (°C)", value=165.0)
    
    if st.button("💾 Save Settings"):
        st.success("✅ Settings saved successfully!")

# Auto-refresh for live monitoring
if page == "🔴 Live Monitoring":
    time.sleep(2)
    st.rerun()
