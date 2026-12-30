from contextlib import asynccontextmanager
from pathlib import Path
from datetime import datetime, timezone
import asyncio, json, random, sqlite3

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "backend" / "enterprisetrack.db"

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS shipments (
          id TEXT PRIMARY KEY, customer TEXT NOT NULL, destination TEXT NOT NULL,
          eta TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS inventory (
          sku TEXT PRIMARY KEY, item TEXT NOT NULL, warehouse TEXT NOT NULL,
          available INTEGER NOT NULL, reorder_level INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS vehicles (
          vehicle_no TEXT PRIMARY KEY, driver TEXT NOT NULL, route TEXT NOT NULL,
          latitude REAL NOT NULL, longitude REAL NOT NULL, status TEXT NOT NULL
        );
        """)
        if con.execute("SELECT COUNT(*) FROM shipments").fetchone()[0] == 0:
            now = datetime.now(timezone.utc).isoformat()
            rows = [
              ("SH-2051","Apex Industrial Co.","Jaipur","Today, 6:30 PM","In transit",now),
              ("SH-2050","Rajasthan Tools","Bikaner","Today, 7:15 PM","In transit",now),
              ("SH-2049","MechNova Works","Udaipur","Tomorrow, 10:00 AM","Delayed",now),
              ("SH-2048","Shree Components","Pali","Today, 4:45 PM","Delivered",now),
              ("SH-2047","Northline Fabricators","Ajmer","Tomorrow, 9:30 AM","Delivered",now),
            ]
            con.executemany("INSERT INTO shipments VALUES (?,?,?,?,?,?)", rows)
        if con.execute("SELECT COUNT(*) FROM inventory").fetchone()[0] == 0:
            con.executemany("INSERT INTO inventory VALUES (?,?,?,?,?)", [
              ("FST-110","Industrial fasteners","Warehouse A",780,300),
              ("BRG-220","Ball bearings","Warehouse A",450,200),
              ("PIP-310","Steel pipes","Warehouse B",120,150),
              ("SAF-410","Safety equipment","Warehouse B",620,250),
              ("WLD-510","Welding electrodes","Warehouse A",85,100),
            ])
        if con.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == 0:
            con.executemany("INSERT INTO vehicles VALUES (?,?,?,?,?,?)", [
              ("RJ19-GA-4821","Rakesh Kumar","Boranada → Basni",26.194,73.005,"In transit"),
              ("RJ19-GB-1902","Mahendra Singh","Basni → Paota",26.238,73.018,"On schedule"),
              ("RJ19-GC-7740","Sunil Choudhary","Boranada → Mandore",26.225,73.045,"Attention"),
              ("RJ19-GD-3215","Imran Khan","Pal Road → Basni",26.270,72.995,"In transit"),
            ])

@asynccontextmanager
async def lifespan(app):
    init_db()
    yield

app = FastAPI(title="EnterpriseTrack", version="1.0.0", description="A compact industrial logistics operations demo.", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

class ShipmentIn(BaseModel):
    customer: str = Field(min_length=2, max_length=100)
    destination: str = Field(min_length=2, max_length=100)
    eta: str = Field(min_length=2, max_length=50)

class StatusIn(BaseModel):
    status: str

@app.get("/api/health")
def health():
    return {"status":"ok","service":"EnterpriseTrack"}

@app.get("/api/summary")
def summary():
    with db() as con:
        shipments = con.execute("SELECT status, COUNT(*) n FROM shipments GROUP BY status").fetchall()
        inv = con.execute("SELECT COUNT(*) n FROM inventory WHERE available <= reorder_level").fetchone()["n"]
        vehicles = con.execute("SELECT COUNT(*) n FROM vehicles").fetchone()["n"]
    counts = {r["status"]:r["n"] for r in shipments}
    return {"total_shipments":sum(counts.values()),"in_transit":counts.get("In transit",0),
            "delivered":counts.get("Delivered",0),"delayed":counts.get("Delayed",0),
            "low_stock":inv,"vehicles":vehicles}

@app.get("/api/shipments")
def shipments(q: str = ""):
    with db() as con:
        if q:
            rows = con.execute("SELECT * FROM shipments WHERE id LIKE ? OR customer LIKE ? OR destination LIKE ? ORDER BY created_at DESC",
                               (f"%{q}%",)*3).fetchall()
        else:
            rows = con.execute("SELECT * FROM shipments ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]

@app.post("/api/shipments", status_code=201)
def add_shipment(item: ShipmentIn):
    with db() as con:
        n = con.execute("SELECT COUNT(*) FROM shipments").fetchone()[0] + 2051
        sid = f"SH-{n}"
        con.execute("INSERT INTO shipments VALUES (?,?,?,?,?,?)",
                    (sid,item.customer,item.destination,item.eta,"In transit",datetime.now(timezone.utc).isoformat()))
        return dict(con.execute("SELECT * FROM shipments WHERE id=?",(sid,)).fetchone())

@app.patch("/api/shipments/{sid}")
def update_shipment(sid: str, item: StatusIn):
    if item.status not in {"In transit","Delivered","Delayed"}:
        raise HTTPException(400,"Invalid shipment status")
    with db() as con:
        cur = con.execute("UPDATE shipments SET status=? WHERE id=?",(item.status,sid))
        if not cur.rowcount: raise HTTPException(404,"Shipment not found")
        return dict(con.execute("SELECT * FROM shipments WHERE id=?",(sid,)).fetchone())

@app.get("/api/inventory")
def inventory():
    with db() as con:
        rows = con.execute("SELECT *, CASE WHEN available <= reorder_level THEN 'Reorder' ELSE 'Healthy' END health FROM inventory ORDER BY item").fetchall()
        return [dict(r) for r in rows]

@app.get("/api/vehicles")
def vehicles():
    with db() as con: return [dict(r) for r in con.execute("SELECT * FROM vehicles ORDER BY vehicle_no")]

@app.websocket("/ws/tracking")
async def tracking(ws: WebSocket):
    await ws.accept()
    try:
        while True:
            with db() as con:
                rows = con.execute("SELECT * FROM vehicles").fetchall()
                result=[]
                for row in rows:
                    v=dict(row)
                    # Demonstration-only GPS simulation. Not connected to physical trackers.
                    v["latitude"] += random.uniform(-0.00045,0.00045)
                    v["longitude"] += random.uniform(-0.00045,0.00045)
                    con.execute("UPDATE vehicles SET latitude=?, longitude=? WHERE vehicle_no=?",
                                (v["latitude"],v["longitude"],v["vehicle_no"]))
                    result.append(v)
            await ws.send_text(json.dumps({"simulated":True,"vehicles":result}))
            await asyncio.sleep(4)
    except WebSocketDisconnect:
        pass

app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True), name="frontend")
