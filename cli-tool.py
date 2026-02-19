"""
AI Batch Optimization Engine - CLI Tool
Command-line interface for batch optimization and analysis
"""

import argparse
import requests
import pandas as pd
from tabulate import tabulate
from datetime import datetime
import sys
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich import box
import time

console = Console()

API_BASE_URL = "http://localhost:8000"

class BatchOptimizerCLI:
    def __init__(self, api_url=API_BASE_URL):
        self.api_url = api_url
        self.check_connection()
    
    def check_connection(self):
        """Check if backend is accessible"""
        try:
            response = requests.get(f"{self.api_url}/", timeout=5)
            if response.status_code == 200:
                console.print("[green]✓ Connected to backend server[/green]")
            else:
                console.print("[yellow]⚠ Backend responded with error[/yellow]")
        except requests.exceptions.RequestException:
            console.print("[red]✗ Cannot connect to backend server[/red]")
            console.print(f"[red]Please ensure server is running at {self.api_url}[/red]")
            sys.exit(1)
    
    def get_plc_status(self):
        """Display current PLC status"""
        console.print("\n[bold cyan]═══ PLC Status ═══[/bold cyan]\n")
        
        try:
            response = requests.get(f"{self.api_url}/api/plc/current")
            data = response.json()
            
            # Reactor status
            reactor_table = Table(title="Reactor R-101", box=box.ROUNDED)
            reactor_table.add_column("Parameter", style="cyan")
            reactor_table.add_column("PV", style="green")
            reactor_table.add_column("SP", style="yellow")
            reactor_table.add_column("Status", style="bold")
            
            reactor_table.add_row(
                "Temperature",
                f"{data['reactor_temp_pv']:.2f} °C",
                f"{data['reactor_temp_sp']:.2f} °C",
                self._get_status_icon(abs(data['reactor_temp_pv'] - data['reactor_temp_sp']) < 2)
            )
            reactor_table.add_row(
                "Pressure",
                f"{data['reactor_pressure_pv']:.2f} bar",
                f"{data['reactor_pressure_sp']:.2f} bar",
                self._get_status_icon(abs(data['reactor_pressure_pv'] - data['reactor_pressure_sp']) < 0.3)
            )
            reactor_table.add_row(
                "Level",
                f"{data['reactor_level_pv']:.1f} %",
                "75.0 %",
                "✓ Normal"
            )
            
            console.print(reactor_table)
            
            # Feed pump status
            pump_table = Table(title="Feed Pump P-201", box=box.ROUNDED)
            pump_table.add_column("Parameter", style="cyan")
            pump_table.add_column("Value", style="green")
            
            pump_table.add_row("Flow Rate PV", f"{data['flow_rate_pv']:.2f} L/min")
            pump_table.add_row("Flow Rate SP", f"{data['flow_rate_sp']:.2f} L/min")
            pump_table.add_row("Agitator Speed", f"{data['agitator_speed']:.0f} RPM")
            
            console.print("\n", pump_table)
            
            # Batch progress
            console.print(f"\n[bold]Batch Phase:[/bold] [cyan]{data['batch_phase']}[/cyan]")
            console.print(f"[bold]Progress:[/bold] [green]{data['batch_progress']:.1f}%[/green]")
            
        except Exception as e:
            console.print(f"[red]Error fetching PLC data: {str(e)}[/red]")
    
    def _get_status_icon(self, is_normal):
        return "✓ Normal" if is_normal else "⚠ Warning"
    
    def list_batches(self, limit=10):
        """List recent batch history"""
        console.print("\n[bold cyan]═══ Batch History ═══[/bold cyan]\n")
        
        try:
            response = requests.get(f"{self.api_url}/api/batches")
            batches = response.json()
            
            table = Table(box=box.ROUNDED)
            table.add_column("Batch ID", style="cyan")
            table.add_column("Temperature", justify="right")
            table.add_column("Flow Rate", justify="right")
            table.add_column("Pressure", justify="right")
            table.add_column("Yield", justify="right", style="green")
            table.add_column("Quality", style="bold")
            
            for batch in batches[:limit]:
                quality_style = {
                    'Excellent': 'green',
                    'Good': 'blue',
                    'Acceptable': 'yellow'
                }.get(batch['quality'], 'white')
                
                table.add_row(
                    batch['id'],
                    f"{batch['temperature']:.1f}°C",
                    f"{batch['flow_rate']:.1f} L/min",
                    f"{batch['pressure']:.2f} bar",
                    f"{batch['yield_value']*100:.2f}%",
                    f"[{quality_style}]{batch['quality']}[/{quality_style}]"
                )
            
            console.print(table)
            
            # Statistics
            df = pd.DataFrame(batches)
            console.print(f"\n[bold]Total Batches:[/bold] {len(batches)}")
            console.print(f"[bold]Average Yield:[/bold] [green]{df['yield_value'].mean()*100:.2f}%[/green]")
            console.print(f"[bold]Average Consistency:[/bold] [green]{df['consistency'].mean()*100:.2f}%[/green]")
            
        except Exception as e:
            console.print(f"[red]Error fetching batch data: {str(e)}[/red]")
    
    def train_model(self):
        """Train the ML model"""
        console.print("\n[bold cyan]═══ Training ML Model ═══[/bold cyan]\n")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("Training model on historical data...", total=None)
            
            try:
                response = requests.post(f"{self.api_url}/api/model/train")
                result = response.json()
                
                if result['status'] == 'success':
                    console.print("[green]✓ Model trained successfully![/green]\n")
                    
                    # Display results
                    results = result['results']
                    console.print(f"[bold]Model Accuracy:[/bold] [green]{results['accuracy']*100:.2f}%[/green]")
                    console.print(f"[bold]Training Samples:[/bold] {len(results)}")
                    
                    # Feature importance
                    importance_table = Table(title="Feature Importance", box=box.ROUNDED)
                    importance_table.add_column("Feature", style="cyan")
                    importance_table.add_column("Importance", justify="right", style="green")
                    
                    for feature, importance in results['feature_importance'].items():
                        importance_table.add_row(
                            feature.replace('_', ' ').title(),
                            f"{importance*100:.1f}%"
                        )
                    
                    console.print("\n", importance_table)
                    
                    # Optimal ranges
                    optimal_table = Table(title="Optimal Parameter Ranges", box=box.ROUNDED)
                    optimal_table.add_column("Parameter", style="cyan")
                    optimal_table.add_column("Min", justify="right")
                    optimal_table.add_column("Optimal", justify="right", style="green")
                    optimal_table.add_column("Max", justify="right")
                    
                    for param, ranges in results['optimal_ranges'].items():
                        optimal_table.add_row(
                            param.replace('_', ' ').title(),
                            f"{ranges['min']:.2f}",
                            f"{ranges['optimal']:.2f}",
                            f"{ranges['max']:.2f}"
                        )
                    
                    console.print("\n", optimal_table)
                    
                else:
                    console.print(f"[red]✗ Training failed: {result.get('message')}[/red]")
                    
            except Exception as e:
                console.print(f"[red]Error during training: {str(e)}[/red]")
    
    def get_recommendations(self):
        """Get optimization recommendations"""
        console.print("\n[bold cyan]═══ Optimization Recommendations ═══[/bold cyan]\n")
        
        try:
            # Get current PLC data
            plc_response = requests.get(f"{self.api_url}/api/plc/current")
            plc_data = plc_response.json()
            
            current_params = {
                'temperature': plc_data['reactor_temp_pv'],
                'flow_rate': plc_data['flow_rate_pv'],
                'pressure': plc_data['reactor_pressure_pv']
            }
            
            # Get recommendations
            rec_response = requests.post(
                f"{self.api_url}/api/optimize",
                json=current_params
            )
            result = rec_response.json()
            
            if result['status'] == 'success':
                recommendations = result['recommendations']
                
                if not recommendations:
                    console.print("[green]✓ All parameters are within optimal ranges![/green]")
                    return
                
                table = Table(box=box.ROUNDED)
                table.add_column("Parameter", style="cyan")
                table.add_column("Current", justify="right")
                table.add_column("Recommended", justify="right", style="green")
                table.add_column("Adjustment", justify="right", style="yellow")
                table.add_column("Priority", style="bold")
                table.add_column("Impact", style="green")
                
                for rec in recommendations:
                    priority_style = "red" if rec['priority'] == 'High' else "yellow"
                    
                    table.add_row(
                        rec['parameter'],
                        f"{rec['current']:.2f}",
                        f"{rec['recommended']:.2f}",
                        f"{rec['adjustment']:+.2f}",
                        f"[{priority_style}]{rec['priority']}[/{priority_style}]",
                        rec['impact']
                    )
                
                console.print(table)
                
                # Implementation guide
                console.print("\n[bold]Implementation Steps:[/bold]")
                console.print("1. Review recommendations with process engineer")
                console.print("2. Implement changes in 10-20% increments")
                console.print("3. Monitor first batch closely")
                console.print("4. Update SCADA setpoints via controlled procedure")
                
            else:
                console.print(f"[yellow]⚠ {result.get('message')}[/yellow]")
                
        except Exception as e:
            console.print(f"[red]Error getting recommendations: {str(e)}[/red]")
    
    def predict_yield(self, temperature, flow_rate, pressure, mixing_time):
        """Predict yield for given parameters"""
        console.print("\n[bold cyan]═══ Yield Prediction ═══[/bold cyan]\n")
        
        try:
            response = requests.post(
                f"{self.api_url}/api/predict",
                params={
                    'temperature': temperature,
                    'flow_rate': flow_rate,
                    'pressure': pressure,
                    'mixing_time': mixing_time
                }
            )
            result = response.json()
            
            if result['status'] == 'success':
                prediction = result['prediction']
                
                console.print(f"[bold]Input Parameters:[/bold]")
                console.print(f"  Temperature: {temperature}°C")
                console.print(f"  Flow Rate: {flow_rate} L/min")
                console.print(f"  Pressure: {pressure} bar")
                console.print(f"  Mixing Time: {mixing_time} min")
                console.print(f"\n[bold]Predicted Yield:[/bold] [green]{prediction['predicted_yield']*100:.2f}%[/green]")
                console.print(f"[bold]Confidence:[/bold] {prediction['confidence']*100:.0f}%")
            else:
                console.print(f"[red]✗ Prediction failed: {result.get('message')}[/red]")
                
        except Exception as e:
            console.print(f"[red]Error during prediction: {str(e)}[/red]")
    
    def monitor_live(self, duration=60):
        """Monitor PLC data in real-time"""
        console.print(f"\n[bold cyan]═══ Live Monitoring ({duration}s) ═══[/bold cyan]\n")
        console.print("[yellow]Press Ctrl+C to stop[/yellow]\n")
        
        try:
            start_time = time.time()
            
            while time.time() - start_time < duration:
                response = requests.get(f"{self.api_url}/api/plc/current")
                data = response.json()
                
                console.clear()
                console.print(f"[bold]Timestamp:[/bold] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                console.print(f"[bold]Phase:[/bold] {data['batch_phase']} | [bold]Progress:[/bold] {data['batch_progress']:.1f}%")
                console.print(f"\n[cyan]Temperature:[/cyan] {data['reactor_temp_pv']:.2f}°C (SP: {data['reactor_temp_sp']:.2f}°C)")
                console.print(f"[cyan]Flow Rate:[/cyan] {data['flow_rate_pv']:.2f} L/min (SP: {data['flow_rate_sp']:.2f} L/min)")
                console.print(f"[cyan]Pressure:[/cyan] {data['reactor_pressure_pv']:.2f} bar (SP: {data['reactor_pressure_sp']:.2f} bar)")
                
                time.sleep(2)
                
        except KeyboardInterrupt:
            console.print("\n[yellow]Monitoring stopped by user[/yellow]")
        except Exception as e:
            console.print(f"[red]Error during monitoring: {str(e)}[/red]")

def main():
    parser = argparse.ArgumentParser(
        description="AI Batch Optimization Engine - CLI Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Status command
    subparsers.add_parser('status', help='Show current PLC status')
    
    # List batches
    list_parser = subparsers.add_parser('list', help='List batch history')
    list_parser.add_argument('-n', '--limit', type=int, default=10, 
                            help='Number of batches to display')
    
    # Train model
    subparsers.add_parser('train', help='Train ML model')
    
    # Get recommendations
    subparsers.add_parser('optimize', help='Get optimization recommendations')
    
    # Predict yield
    predict_parser = subparsers.add_parser('predict', help='Predict yield for parameters')
    predict_parser.add_argument('--temp', type=float, required=True, help='Temperature (°C)')
    predict_parser.add_argument('--flow', type=float, required=True, help='Flow rate (L/min)')
    predict_parser.add_argument('--pressure', type=float, required=True, help='Pressure (bar)')
    predict_parser.add_argument('--time', type=float, required=True, help='Mixing time (min)')
    
    # Monitor live
    monitor_parser = subparsers.add_parser('monitor', help='Monitor PLC data live')
    monitor_parser.add_argument('-d', '--duration', type=int, default=60,
                               help='Monitoring duration in seconds')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # Initialize CLI
    cli = BatchOptimizerCLI()
    
    # Execute command
    if args.command == 'status':
        cli.get_plc_status()
    elif args.command == 'list':
        cli.list_batches(args.limit)
    elif args.command == 'train':
        cli.train_model()
    elif args.command == 'optimize':
        cli.get_recommendations()
    elif args.command == 'predict':
        cli.predict_yield(args.temp, args.flow, args.pressure, args.time)
    elif args.command == 'monitor':
        cli.monitor_live(args.duration)

if __name__ == "__main__":
    main()
