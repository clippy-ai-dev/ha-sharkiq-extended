"""Constants for Shark IQ Extended."""

import logging

DOMAIN = "sharkiq_extended"
LOGGER = logging.getLogger(__package__)

SHARK = "Shark"

# Config
CONF_EUROPE = "europe"

# Attributes
ATTR_ROOMS = "rooms"
ATTR_ROOM_MAP = "room_map"
ATTR_MOP_ATTACHED = "mop_plate_attached"
ATTR_DOCK_SENSORS = "dock_sensor_data"
ATTR_CLEANING_PARAMS = "cleaning_parameters"
ATTR_FLOW_MODE = "flow_mode"

# Platforms
PLATFORMS = ["vacuum", "sensor", "select"]

# Update interval (seconds)
UPDATE_INTERVAL = 30

# --- V3 API constants (from traffic capture) ---

# Operating modes
OPERATING_MODE_STOP = 0
OPERATING_MODE_PAUSE = 1
OPERATING_MODE_START = 2
OPERATING_MODE_RETURN = 3
OPERATING_MODE_EXPLORE = 4
OPERATING_MODE_MOP = 7
OPERATING_MODE_VACUUM_AND_MOP = 8

# Power modes
POWER_MODE_NORMAL = 0
POWER_MODE_ECO = 1
POWER_MODE_MAX = 2

# Flow modes (water level for mopping)
FLOW_MODE_OFF = 0
FLOW_MODE_LOW = 1
FLOW_MODE_MEDIUM = 2
FLOW_MODE_HIGH = 3

FLOW_MODE_NAMES = {
    FLOW_MODE_OFF: "Off",
    FLOW_MODE_LOW: "Low",
    FLOW_MODE_MEDIUM: "Medium",
    FLOW_MODE_HIGH: "High",
}

# Clean types
CLEAN_TYPE_DRY = "dry"
CLEAN_TYPE_WET = "wet"

# Ayla property names (V3 / extended)
PROP_AREAS_TO_CLEAN_V3 = "SET_AreasToClean_V3"
PROP_GET_AREAS_TO_CLEAN_V3 = "GET_AreasToClean_V3"
PROP_FLOW_MODE = "SET_Flow_Mode"
PROP_GET_CLEANING_PARAMS = "GET_CleaningParameters"
PROP_GET_DOCK_SENSOR_DATA = "GET_DockSensorData"
PROP_GET_MOP_PLATE_ATTACHED = "GET_MopPlateAttached"
PROP_GET_LIVE_LOCATION = "GET_LiveLocation"
PROP_MOBILE_APP_ROOM_DEFINITION = "Mobile_App_Room_Definition"
PROP_GET_PERSISTENT_FLOOR_1 = "GET_Persistent_Floor_1"
PROP_GET_VISUAL_FLOOR_1 = "GET_Visual_Floor_1"
PROP_GET_ZONES = "GET_Zones"
