from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
import analytics
from schemas import Page1Response, Page2Response, Page3Response
from fastapi.responses import FileResponse

app = FastAPI(title="Retail Sales Analytics API", version="1.0.0")

# Frontend connect karnyasathi CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/filters")
def read_filters():
    return analytics.get_filter_options()

@app.get("/api/page1", response_model=Page1Response)
def read_page1(
    year: Optional[int] = Query(None),
    region: Optional[str] = Query("All"),
    category: Optional[str] = Query("All"),
):
    return analytics.get_page1_data(year, region, category)

@app.get("/api/page2", response_model=Page2Response)
def read_page2(
    year: Optional[int] = Query(None),
    region: Optional[str] = Query("All"),
    category: Optional[str] = Query("All"),
):
    return analytics.get_page2_data(year, region, category)

@app.get("/api/page3", response_model=Page3Response)
def read_page3(
    year: Optional[int] = Query(None),
    region: Optional[str] = Query("All"),
    category: Optional[str] = Query("All"),
):
    return analytics.get_page3_recommendations(year, region, category)



@app.get("/")
def serve_dashboard():
    return FileResponse("frontend/index.html")