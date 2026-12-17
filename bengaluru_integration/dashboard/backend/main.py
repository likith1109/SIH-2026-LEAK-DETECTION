"""
FastAPI backend for the JalRakshak monitoring dashboard
Provides REST/JSON endpoints to the React + Vite frontend.
"""

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from . import adapter

app = FastAPI(
    title="JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation",
    description="Water-consumption monitoring, anomaly flags, persistence review and source tracing for recorded IIIT Bangalore readings; hydraulic simulation and experimental leak-localisation evaluation; generated examples demonstrating event rules. SDG 9: Industry, Innovation and Infrastructure.",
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


# IIITB recorded-data endpoints are separate from the preserved synthetic API.
from . import meter_adapter
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

@app.get('/api/recordings')
def recordings():
    return meter_adapter.catalog()

@app.get('/api/recordings/frame')
def recorded_frame(index: int = Query(0, ge=0)):
    try:
        return meter_adapter.frame(index)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

@app.get('/api/recordings/series')
def recorded_series(meter_id: str, index: int = Query(0, ge=0)):
    try:
        return meter_adapter.series(meter_id,index)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

@app.get('/api/recordings/trace')
def recorded_trace(record_id: str):
    try:
        return meter_adapter.trace(record_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

@app.get('/api/recordings/source/{filename}')
def source_csv(filename: str):
    source=meter_adapter.ROOT/'third_party/iiitb/data'
    allowed={p.name for p in source.glob('Water_History_*.csv')}
    if filename not in allowed:
        raise HTTPException(status_code=404, detail='Unknown history source file')
    return FileResponse(source/filename,media_type='text/csv',filename=filename)

from . import recorded_analysis

@app.get('/api/recordings/assets')
def recorded_assets():
    return recorded_analysis.assets()

@app.get('/api/recordings/deployment-diagram')
def deployment_diagram():
    return FileResponse(meter_adapter.ROOT/'third_party/iiitb/data/deployment_diagram.png',media_type='image/png')

@app.get('/api/recordings/analysis')
def recorded_analysis_view(meter_id: str, index: int = Query(0, ge=0)):
    try:
        return recorded_analysis.analysis(meter_id,index)
    except KeyError as exc:
        raise HTTPException(status_code=404,detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=422,detail=str(exc))

from . import simulation_study

@app.get('/api/simulation-study')
def simulation_catalog():
    return simulation_study.catalog()

@app.get('/api/simulation-study/scenario')
def simulation_scenario(scenario_id: str, method: str = 'baseline'):
    try:
        return simulation_study.scenario(scenario_id,method)
    except KeyError as exc:
        raise HTTPException(status_code=404,detail=str(exc))

@app.get('/api/controlled-experiments')
def controlled_experiments():
    return simulation_study.controls()

# Build once; then one local server serves both UI and API, with no CDN dependency.
frontend=Path(__file__).resolve().parents[1]/'frontend/dist'
if frontend.exists():
    app.mount('/', StaticFiles(directory=frontend,html=True),name='dashboard')
