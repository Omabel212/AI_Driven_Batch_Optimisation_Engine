"""
PLC Integration Module
Supports OPC-UA, Modbus TCP, and Siemens S7 communication
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List
import logging

# OPC-UA
try:
    from opcua import Client as OPCClient
    from opcua import ua
    OPCUA_AVAILABLE = True
except ImportError:
    OPCUA_AVAILABLE = False
    logging.warning("opcua library not installed. Install with: pip install opcua")

# Modbus TCP
try:
    from pymodbus.client import ModbusTcpClient
    from pymodbus.constants import Endian
    from pymodbus.payload import BinaryPayloadDecoder
    MODBUS_AVAILABLE = True
except ImportError:
    MODBUS_AVAILABLE = False
    logging.warning("pymodbus library not installed. Install with: pip install pymodbus")

# Siemens S7
try:
    import snap7
    from snap7.util import get_real, set_real
    SNAP7_AVAILABLE = True
except ImportError:
    SNAP7_AVAILABLE = False
    logging.warning("snap7 library not installed. Install with: pip install python-snap7")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PLCInterface(ABC):
    """Abstract base class for PLC communication"""
    
    @abstractmethod
    def connect(self) -> bool:
        """Establish connection to PLC"""
        pass
    
    @abstractmethod
    def disconnect(self):
        """Close connection to PLC"""
        pass
    
    @abstractmethod
    def read_tag(self, tag_name: str) -> Any:
        """Read a single tag from PLC"""
        pass
    
    @abstractmethod
    def write_tag(self, tag_name: str, value: Any) -> bool:
        """Write a single tag to PLC"""
        pass
    
    @abstractmethod
    def read_multiple(self, tag_names: List[str]) -> Dict[str, Any]:
        """Read multiple tags from PLC"""
        pass


class OPCUAClient(PLCInterface):
    """OPC-UA client for industrial PLC communication"""
    
    def __init__(self, endpoint_url: str, timeout: int = 5):
        """
        Initialize OPC-UA client
        
        Args:
            endpoint_url: OPC-UA server endpoint (e.g., "opc.tcp://192.168.1.100:4840")
            timeout: Connection timeout in seconds
        """
        if not OPCUA_AVAILABLE:
            raise ImportError("opcua library not installed")
        
        self.endpoint_url = endpoint_url
        self.timeout = timeout
        self.client = None
        self.connected = False
        
        # Tag mapping (customize based on your PLC)
        self.tag_map = {
            'reactor_temp_pv': 'ns=2;s=Reactor.Temperature.PV',
            'reactor_temp_sp': 'ns=2;s=Reactor.Temperature.SP',
            'reactor_pressure_pv': 'ns=2;s=Reactor.Pressure.PV',
            'reactor_pressure_sp': 'ns=2;s=Reactor.Pressure.SP',
            'reactor_level_pv': 'ns=2;s=Reactor.Level.PV',
            'flow_rate_pv': 'ns=2;s=FeedPump.FlowRate.PV',
            'flow_rate_sp': 'ns=2;s=FeedPump.FlowRate.SP',
            'agitator_speed': 'ns=2;s=Reactor.Agitator.Speed',
            'batch_phase': 'ns=2;s=Batch.Phase',
            'batch_progress': 'ns=2;s=Batch.Progress'
        }
    
    def connect(self) -> bool:
        """Connect to OPC-UA server"""
        try:
            self.client = OPCClient(self.endpoint_url, timeout=self.timeout)
            self.client.connect()
            self.connected = True
            logger.info(f"Connected to OPC-UA server at {self.endpoint_url}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to OPC-UA server: {e}")
            self.connected = False
            return False
    
    def disconnect(self):
        """Disconnect from OPC-UA server"""
        if self.client and self.connected:
            try:
                self.client.disconnect()
                self.connected = False
                logger.info("Disconnected from OPC-UA server")
            except Exception as e:
                logger.error(f"Error disconnecting: {e}")
    
    def read_tag(self, tag_name: str) -> Any:
        """Read single tag from OPC-UA server"""
        if not self.connected:
            raise ConnectionError("Not connected to OPC-UA server")
        
        try:
            node_id = self.tag_map.get(tag_name, tag_name)
            node = self.client.get_node(node_id)
            value = node.get_value()
            return value
        except Exception as e:
            logger.error(f"Error reading tag {tag_name}: {e}")
            return None
    
    def write_tag(self, tag_name: str, value: Any) -> bool:
        """Write single tag to OPC-UA server"""
        if not self.connected:
            raise ConnectionError("Not connected to OPC-UA server")
        
        try:
            node_id = self.tag_map.get(tag_name, tag_name)
            node = self.client.get_node(node_id)
            
            # Determine data type
            if isinstance(value, bool):
                dv = ua.DataValue(ua.Variant(value, ua.VariantType.Boolean))
            elif isinstance(value, int):
                dv = ua.DataValue(ua.Variant(value, ua.VariantType.Int32))
            elif isinstance(value, float):
                dv = ua.DataValue(ua.Variant(value, ua.VariantType.Float))
            else:
                dv = ua.DataValue(ua.Variant(str(value), ua.VariantType.String))
            
            node.set_value(dv)
            logger.info(f"Wrote {value} to {tag_name}")
            return True
        except Exception as e:
            logger.error(f"Error writing tag {tag_name}: {e}")
            return False
    
    def read_multiple(self, tag_names: List[str]) -> Dict[str, Any]:
        """Read multiple tags from OPC-UA server"""
        results = {}
        for tag_name in tag_names:
            results[tag_name] = self.read_tag(tag_name)
        return results
    
    def subscribe_to_changes(self, tag_names: List[str], callback):
        """Subscribe to tag changes (monitoring)"""
        if not self.connected:
            raise ConnectionError("Not connected to OPC-UA server")
        
        try:
            subscription = self.client.create_subscription(500, callback)
            for tag_name in tag_names:
                node_id = self.tag_map.get(tag_name, tag_name)
                node = self.client.get_node(node_id)
                subscription.subscribe_data_change(node)
            logger.info(f"Subscribed to {len(tag_names)} tags")
        except Exception as e:
            logger.error(f"Error subscribing to tags: {e}")


class ModbusTCPClient(PLCInterface):
    """Modbus TCP client for PLC communication"""
    
    def __init__(self, host: str, port: int = 502, unit_id: int = 1):
        """
        Initialize Modbus TCP client
        
        Args:
            host: PLC IP address
            port: Modbus TCP port (default 502)
            unit_id: Modbus unit/slave ID
        """
        if not MODBUS_AVAILABLE:
            raise ImportError("pymodbus library not installed")
        
        self.host = host
        self.port = port
        self.unit_id = unit_id
        self.client = None
        self.connected = False
        
        # Register mapping (customize based on your PLC)
        self.register_map = {
            'reactor_temp_pv': {'type': 'holding', 'address': 1000, 'count': 2},
            'reactor_temp_sp': {'type': 'holding', 'address': 1002, 'count': 2},
            'reactor_pressure_pv': {'type': 'holding', 'address': 1004, 'count': 2},
            'reactor_pressure_sp': {'type': 'holding', 'address': 1006, 'count': 2},
            'flow_rate_pv': {'type': 'holding', 'address': 1008, 'count': 2},
            'flow_rate_sp': {'type': 'holding', 'address': 1010, 'count': 2},
            'batch_progress': {'type': 'holding', 'address': 1012, 'count': 2}
        }
    
    def connect(self) -> bool:
        """Connect to Modbus TCP server"""
        try:
            self.client = ModbusTcpClient(self.host, port=self.port)
            self.connected = self.client.connect()
            if self.connected:
                logger.info(f"Connected to Modbus TCP at {self.host}:{self.port}")
            return self.connected
        except Exception as e:
            logger.error(f"Failed to connect to Modbus TCP: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from Modbus TCP server"""
        if self.client and self.connected:
            self.client.close()
            self.connected = False
            logger.info("Disconnected from Modbus TCP")
    
    def read_tag(self, tag_name: str) -> Any:
        """Read single tag from Modbus"""
        if not self.connected:
            raise ConnectionError("Not connected to Modbus server")
        
        try:
            reg_info = self.register_map.get(tag_name)
            if not reg_info:
                raise ValueError(f"Unknown tag: {tag_name}")
            
            # Read holding registers
            result = self.client.read_holding_registers(
                reg_info['address'],
                reg_info['count'],
                unit=self.unit_id
            )
            
            if result.isError():
                logger.error(f"Modbus read error for {tag_name}")
                return None
            
            # Decode as float (big-endian)
            decoder = BinaryPayloadDecoder.fromRegisters(
                result.registers,
                byteorder=Endian.Big,
                wordorder=Endian.Big
            )
            value = decoder.decode_32bit_float()
            
            return value
            
        except Exception as e:
            logger.error(f"Error reading tag {tag_name}: {e}")
            return None
    
    def write_tag(self, tag_name: str, value: float) -> bool:
        """Write single tag to Modbus"""
        if not self.connected:
            raise ConnectionError("Not connected to Modbus server")
        
        try:
            reg_info = self.register_map.get(tag_name)
            if not reg_info:
                raise ValueError(f"Unknown tag: {tag_name}")
            
            # Convert float to registers (big-endian)
            import struct
            packed = struct.pack('>f', value)
            registers = struct.unpack('>HH', packed)
            
            result = self.client.write_registers(
                reg_info['address'],
                registers,
                unit=self.unit_id
            )
            
            if result.isError():
                logger.error(f"Modbus write error for {tag_name}")
                return False
            
            logger.info(f"Wrote {value} to {tag_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error writing tag {tag_name}: {e}")
            return False
    
    def read_multiple(self, tag_names: List[str]) -> Dict[str, Any]:
        """Read multiple tags from Modbus"""
        results = {}
        for tag_name in tag_names:
            results[tag_name] = self.read_tag(tag_name)
        return results


class SiemensS7Client(PLCInterface):
    """Siemens S7 PLC client using python-snap7"""
    
    def __init__(self, ip_address: str, rack: int = 0, slot: int = 1):
        """
        Initialize Siemens S7 client
        
        Args:
            ip_address: PLC IP address
            rack: PLC rack number
            slot: PLC slot number
        """
        if not SNAP7_AVAILABLE:
            raise ImportError("python-snap7 library not installed")
        
        self.ip_address = ip_address
        self.rack = rack
        self.slot = slot
        self.client = snap7.client.Client()
        self.connected = False
        
        # DB mapping (customize based on your PLC)
        self.db_map = {
            'reactor_temp_pv': {'db': 1, 'offset': 0},
            'reactor_temp_sp': {'db': 1, 'offset': 4},
            'reactor_pressure_pv': {'db': 1, 'offset': 8},
            'reactor_pressure_sp': {'db': 1, 'offset': 12},
            'flow_rate_pv': {'db': 1, 'offset': 16},
            'flow_rate_sp': {'db': 1, 'offset': 20},
            'batch_progress': {'db': 1, 'offset': 24}
        }
    
    def connect(self) -> bool:
        """Connect to Siemens S7 PLC"""
        try:
            self.client.connect(self.ip_address, self.rack, self.slot)
            self.connected = True
            logger.info(f"Connected to Siemens S7 at {self.ip_address}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to S7 PLC: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from S7 PLC"""
        if self.connected:
            self.client.disconnect()
            self.connected = False
            logger.info("Disconnected from S7 PLC")
    
    def read_tag(self, tag_name: str) -> Any:
        """Read single tag from S7 PLC"""
        if not self.connected:
            raise ConnectionError("Not connected to S7 PLC")
        
        try:
            db_info = self.db_map.get(tag_name)
            if not db_info:
                raise ValueError(f"Unknown tag: {tag_name}")
            
            # Read 4 bytes (REAL/Float)
            data = self.client.db_read(db_info['db'], db_info['offset'], 4)
            value = get_real(data, 0)
            
            return value
            
        except Exception as e:
            logger.error(f"Error reading tag {tag_name}: {e}")
            return None
    
    def write_tag(self, tag_name: str, value: float) -> bool:
        """Write single tag to S7 PLC"""
        if not self.connected:
            raise ConnectionError("Not connected to S7 PLC")
        
        try:
            db_info = self.db_map.get(tag_name)
            if not db_info:
                raise ValueError(f"Unknown tag: {tag_name}")
            
            # Prepare data
            data = bytearray(4)
            set_real(data, 0, value)
            
            # Write to DB
            self.client.db_write(db_info['db'], db_info['offset'], data)
            logger.info(f"Wrote {value} to {tag_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error writing tag {tag_name}: {e}")
            return False
    
    def read_multiple(self, tag_names: List[str]) -> Dict[str, Any]:
        """Read multiple tags from S7 PLC"""
        results = {}
        for tag_name in tag_names:
            results[tag_name] = self.read_tag(tag_name)
        return results


# Factory function
def create_plc_client(plc_type: str, **kwargs) -> PLCInterface:
    """
    Factory function to create appropriate PLC client
    
    Args:
        plc_type: Type of PLC ("opcua", "modbus", or "s7")
        **kwargs: Connection parameters specific to PLC type
    
    Returns:
        PLCInterface instance
    
    Example:
        # OPC-UA
        client = create_plc_client("opcua", endpoint_url="opc.tcp://192.168.1.100:4840")
        
        # Modbus TCP
        client = create_plc_client("modbus", host="192.168.1.100", port=502)
        
        # Siemens S7
        client = create_plc_client("s7", ip_address="192.168.1.100", rack=0, slot=1)
    """
    plc_type = plc_type.lower()
    
    if plc_type == "opcua":
        return OPCUAClient(**kwargs)
    elif plc_type == "modbus":
        return ModbusTCPClient(**kwargs)
    elif plc_type == "s7" or plc_type == "siemens":
        return SiemensS7Client(**kwargs)
    else:
        raise ValueError(f"Unknown PLC type: {plc_type}")


# Example usage
if __name__ == "__main__":
    # Example: OPC-UA connection
    print("=== OPC-UA Example ===")
    try:
        opcua = create_plc_client("opcua", endpoint_url="opc.tcp://localhost:4840")
        if opcua.connect():
            # Read tags
            tags_to_read = ['reactor_temp_pv', 'flow_rate_pv', 'reactor_pressure_pv']
            values = opcua.read_multiple(tags_to_read)
            print("Read values:", values)
            
            # Write setpoint
            opcua.write_tag('reactor_temp_sp', 175.0)
            
            opcua.disconnect()
    except Exception as e:
        print(f"OPC-UA example failed: {e}")
    
    print("\n=== Modbus TCP Example ===")
    try:
        modbus = create_plc_client("modbus", host="192.168.1.100", port=502)
        if modbus.connect():
            temp = modbus.read_tag('reactor_temp_pv')
            print(f"Temperature: {temp}°C")
            modbus.disconnect()
    except Exception as e:
        print(f"Modbus example failed: {e}")
    
    print("\n=== Siemens S7 Example ===")
    try:
        s7 = create_plc_client("s7", ip_address="192.168.1.100")
        if s7.connect():
            values = s7.read_multiple(['reactor_temp_pv', 'flow_rate_pv'])
            print("S7 values:", values)
            s7.disconnect()
    except Exception as e:
        print(f"S7 example failed: {e}")
