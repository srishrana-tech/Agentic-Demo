# from fastapi import FastAPI, Request

# from fastapi.responses import HTMLResponse

# from fastapi.templating import Jinja2Templates

# import os, requests
 
# from dotenv import load_dotenv

# load_dotenv()
# app = FastAPI()

# templates = Jinja2Templates(directory="templates")

# NETBOX_URL = os.getenv("NETBOX_URL")
# NETBOX_TOKEN = os.getenv("NETBOX_TOKEN")
 
# def fetch_all_devices():

#     assert NETBOX_TOKEN, "Set NETBOX_TOKEN env var"

#     headers = {"Authorization": f"Token {NETBOX_TOKEN}"}

#     url = f"{NETBOX_URL}/api/dcim/devices/?limit=100"

#     devices = []

#     while url:

#         r = requests.get(url, headers=headers, timeout=20)

#         r.raise_for_status()

#         data = r.json()

#         devices.extend(data.get("results", []))

#         url = data.get("next")

#     return devices
 
# @app.get("/", response_class=HTMLResponse)

# def index(request: Request):

#     devices = fetch_all_devices()

#     # simple aggregations for summary cards/charts

#     agg_type, agg_role, agg_site = {}, {}, {}

#     for d in devices:

#         t = (d.get("device_type") or {}).get("model") or "Unknown"

#         r = (d.get("role") or {}).get("name") or "Unknown"

#         s = (d.get("site") or {}).get("name") or "Unknown"

#         agg_type[t] = agg_type.get(t, 0) + 1

#         agg_role[r] = agg_role.get(r, 0) + 1

#         agg_site[s] = agg_site.get(s, 0) + 1
 
#     return templates.TemplateResponse("index.html", {

#         "request": request,

#         "devices": devices,

#         "agg_type": agg_type,

#         "agg_role": agg_role,

#         "agg_site": agg_site,

#         "netbox_url": NETBOX_URL,

#     })

 
from fastapi import FastAPI, Request
# NEW: Import CORSMiddleware
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse  # NEW: Added JSONResponse
from fastapi.templating import Jinja2Templates
import os
import requests
from dotenv import load_dotenv

load_dotenv(dotenv_path=".env")
app = FastAPI()

# NEW: Add CORS middleware
# This allows your React frontend (e.g., http://localhost:3000)
# to make requests to this backend (e.g., http://localhost:8000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Be more restrictive in production!
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

templates = Jinja2Templates(directory="templates")

NETBOX_URL = os.getenv("NETBOX_URL")
NETBOX_TOKEN = os.getenv("NETBOX_TOKEN")


def fetch_all_devices():
    assert NETBOX_TOKEN, "Set NETBOX_TOKEN env var"
    headers = {"Authorization": f"Token {NETBOX_TOKEN}"}
    url = f"{NETBOX_URL}/api/dcim/devices/?limit=100"
    devices = []
    while url:
        try:
            r = requests.get(url, headers=headers, timeout=20)
            r.raise_for_status()
            data = r.json()
            devices.extend(data.get("results", []))
            url = data.get("next")
        except requests.exceptions.RequestException as e:
            print(f"Error fetching devices: {e}")
            url = None  # Stop loop on error
    return devices


# NEW: Helper function to transform NetBox data to match React component
def transform_device_data(device):
    """
    Transforms a single NetBox device object into the format
    expected by the InventoryItem type in React.
    """
    # Helper to safely get nested values
    def get_nested(obj, *keys, default="Unknown"):
        temp = obj
        for key in keys:
            if isinstance(temp, dict):
                temp = temp.get(key)
            else:
                return default
        return temp if temp is not None else default

    # Mapping logic
    status_label = get_nested(device, "status", "label")
    site_status_label = get_nested(device, "site", "status", "label")

    return {
        "Nodename": get_nested(device, "name", default="No Name"),
        "SiteID": get_nested(device, "site", "name"),
        "EquipmentType": get_nested(device, "device_type", "model"),
        # Map NetBox status to the "Faulty" or "Active" expected by the frontend
        "EquipmentStatus": "Faulty" if status_label not in ["Active"] else "Active",
        "Region": get_nested(device, "site", "region", "name"),
        # Map Site status to "Inactive" or "Active"
        "SiteStatus": "Inactive" if site_status_label not in ["Active"] else "Active",
    }


# NEW: API Endpoint for React Frontend


@app.get("/debug-env")
def debug_env():
    return {
        "NETBOX_URL": NETBOX_URL,
        "NETBOX_TOKEN": NETBOX_TOKEN
    }


@app.get("/api/inventory", response_class=JSONResponse)
def get_inventory_data():
    """
    This endpoint fetches all device data from NetBox,
    transforms it, and returns it as JSON for the React UI.
    """
    devices_raw = fetch_all_devices()
    
    # Transform data for the inventory table
    inventory_table_data = [transform_device_data(d) for d in devices_raw]

    # --- Re-create the aggregations for KPI cards ---
    agg_type, agg_role, agg_site, agg_status_mapped = {}, {}, {}, {}
    unique_types, unique_statuses, unique_regions = set(), set(), set()

    for item in inventory_table_data:
        t = item["EquipmentType"]
        r = item["Region"]  # Using Region for this example
        s = item["SiteID"]
        status = item["EquipmentStatus"]

        agg_type[t] = agg_type.get(t, 0) + 1
        agg_role[r] = agg_role.get(r, 0) + 1
        agg_site[s] = agg_site.get(s, 0) + 1
        agg_status_mapped[status] = agg_status_mapped.get(status, 0) + 1

        # Collect unique values for filters
        unique_types.add(t)
        unique_statuses.add(status)
        unique_regions.add(r)

    # --- Prepare the final JSON response ---
    
    # Create the metrics object for KPI cards
    metrics = {
        "totalItems": len(inventory_table_data),
        "totalDevices": len(inventory_table_data), 
        "faultyDevices": agg_status_mapped.get("Faulty", 0), 
        "totalSites": agg_status_mapped.get("Active", 0),
        "ActiveSites" : agg_status_mapped.get("Active", 0),
        "totalRegions": len(unique_regions),
        "totalTypes": len(unique_types)
    }

    # Create the filters object
    filters = {
        "uniqueTypes": sorted(list(unique_types)),
        "uniqueStatuses": sorted(list(unique_statuses)),
        "uniqueRegions": sorted(list(unique_regions)),
    }

    return {
        "inventory": inventory_table_data,
        "metrics": metrics,
        "filters": filters,
    }


# This original endpoint can remain if you still need it
@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    devices = fetch_all_devices()
    # simple aggregations for summary cards/charts
    agg_type, agg_role, agg_site = {}, {}, {}
    for d in devices:
        t = (d.get("device_type") or {}).get("model") or "Unknown"
        r = (d.get("role") or {}).get("name") or "Unknown"
        s = (d.get("site") or {}).get("name") or "Unknown"
        agg_type[t] = agg_type.get(t, 0) + 1
        agg_role[r] = agg_role.get(r, 0) + 1
        agg_site[s] = agg_site.get(s, 0) + 1

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "devices": devices,
            "agg_type": agg_type,
            "agg_role": agg_role,
            "agg_site": agg_site,
            "netbox_url": NETBOX_URL,
        },
    )