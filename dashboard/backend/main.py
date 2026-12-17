"""
FastAPI backend for the JalRakshak monitoring dashboard
Provides REST/JSON endpoints to the React + Vite frontend.
"""

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from . import adapter

app = FastAPI(
    title="JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation",
    description="Backend API serving simulation telemetry, network topology, and demo-derived decision support.",
    version="1.0.0"
)

# Enable CORS for local Vite dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/scenarios")
def get_scenarios():
    """List all available simulation scenarios."""
    try:
        return {
            "status": "success",
            "scenarios": adapter.get_available_scenarios()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/network")
def get_network(scenario_id: str = Query("normal", description="Scenario ID e.g. normal, leak_1..4")):
    """Get network topology, node coordinates, link connectivity, and sensor placement."""
    try:
        data = adapter.load_graph_structure(scenario_id)
        return {
            "status": "success",
            "data": data
        }
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/timeseries")
def get_timeseries(
    scenario_id: str = Query("normal", description="Scenario ID"),
    timestep: int = Query(0, description="Timestep in seconds (0..86400)")
):
    """Get dynamic node and link telemetry for a given scenario and timestep."""
    try:
        frame = adapter.load_timeseries_frame(scenario_id, timestep)
        return {
            "status": "success",
            "data": frame
        }
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/anomaly-details")
def get_anomaly_details(
    scenario_id: str = Query("normal", description="Scenario ID"),
    timestep: int = Query(None, description="Optional current timestep in seconds")
):
    """Get anomaly status, P5 demo-derived isolation plan, and alert preview."""
    try:
        details = adapter.get_anomaly_and_action_details(scenario_id, timestep)
        return {
            "status": "success",
            "data": details
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/health")
def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "p5_dashboard_backend"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
