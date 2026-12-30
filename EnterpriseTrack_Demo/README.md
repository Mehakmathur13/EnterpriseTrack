# EnterpriseTrack — Mini Full-Stack Demo

A compact industrial logistics operations demo built with FastAPI, SQLite, WebSockets and Leaflet.

## Run on Windows
1. Extract the ZIP.
2. Open the extracted `EnterpriseTrack_Demo` folder.
3. Double-click `run_windows.bat`.
4. Wait for `Application startup complete.` in the terminal.
5. Open http://127.0.0.1:8001 if the browser did not open.

The first run creates a local `.venv` and installs the two Python dependencies. Internet access is needed for installation and for the external map tiles/fonts.

## Included functionality
- Landing page with navigation into the operations workspace.
- Dashboard summary cards backed by SQLite.
- Shipment list, search, create shipment, and update status.
- Inventory list with reorder-level health indicators.
- Fleet and driver register.
- Interactive OpenStreetMap-based vehicle map.
- WebSocket vehicle-position updates (simulated demonstration GPS).

## API endpoints
- `GET /api/health`
- `GET /api/summary`
- `GET /api/shipments?q=`
- `POST /api/shipments`
- `PATCH /api/shipments/{shipment_id}`
- `GET /api/inventory`
- `GET /api/vehicles`
- `WS /ws/tracking`

## Important demo limitation
Vehicle coordinates are generated and updated locally to demonstrate live map refresh. This is **not real GPS tracking** and is not connected to vehicles or GPS hardware. Sample company, shipment, driver and inventory records are fictional demonstration data.

## Stack
Python · FastAPI · SQLite · HTML/CSS/JavaScript · WebSockets · Leaflet · OpenStreetMap
