# ----------------------------------------------------------------------------
# IMPORTS
# ----------------------------------------------------------------------------

# FastAPI: the web framework itself, used to create the app and define routes.
# Depends: used for "Dependency Injection" - lets us reuse logic (like DB
#          sessions or auth checks) across multiple routes without repeating code.
# HTTPException: lets us return proper HTTP error responses (like 404 Not Found).
# Query: lets us define and validate query parameters (e.g. ?page=1&limit=5)
#        with defaults, types, and validation rules.
from fastapi import FastAPI, Depends, HTTPException, Query

# Session: the type representing a single database session/connection.
# We import this from SQLAlchemy's ORM (Object Relational Mapper) module,
# which lets us interact with the database using Python objects/classes
# instead of writing raw SQL queries.
from sqlalchemy.orm import Session

# engine: the SQLAlchemy "engine" object that manages the actual connection
#         to the PostgreSQL database (created in database.py using DATABASE_URL).
# SessionLocal: a factory function that creates new database sessions when called.
# Both are imported from our own database.py file (local module, not a library).
from database import engine, SessionLocal

# models: our local module containing SQLAlchemy ORM model classes (e.g. Blog),
#         which map Python classes to actual database tables.
# schemas: our local module containing Pydantic models (e.g. BlogCreate,
#          BlogResponse) used for validating request/response data shapes.
import models, schemas

# create_token: a function (from our own auth.py) that generates a JWT
#               access token for a user.
# verify_token: a function (from our own auth.py) that checks if a request's
#               token is valid - used to protect routes that require login.
from auth import create_token, verify_token


# ----------------------------------------------------------------------------
# DATABASE TABLE CREATION
# ----------------------------------------------------------------------------

# This line tells SQLAlchemy: "look at every model class that inherits from
# Base (in models.py), and create the corresponding table in the database
# IF it doesn't already exist." It runs once when the app starts.
# 'bind=engine' tells it which database connection to use.
models.Base.metadata.create_all(bind=engine)


# ----------------------------------------------------------------------------
# APP INITIALIZATION
# ----------------------------------------------------------------------------

# Creates the actual FastAPI application instance.
# This 'app' object is what Uvicorn runs, and what we attach all our routes to.
app = FastAPI()


# ----------------------------------------------------------------------------
# DATABASE DEPENDENCY
# ----------------------------------------------------------------------------

# This is a "dependency function" used with FastAPI's Depends() system.
# Purpose: open a new DB session for each incoming request, and make sure
# it's properly closed afterward - even if an error occurs.
def get_db():
    db = SessionLocal()   # Create a new database session for this request.
    try:
        yield db          # 'yield' hands the session to the route function
                           # that needs it, then pauses here until the route
                           # function finishes executing.
    finally:
        db.close()         # Always close the session afterward, to release
                           # the DB connection back to the pool (prevents
                           # connection leaks).


# ----------------------------------------------------------------------------
# LOGIN ROUTE
# ----------------------------------------------------------------------------

# @app.post("/login") registers this function to handle POST requests
# sent to the "/login" URL path.
@app.post("/login")
def login():
    # NOTE: This is a placeholder login - it doesn't check a real username
    # or password, it just always issues a token for "admin".
    # In a real app, you'd verify credentials against the database here.
    return {
        "access_token": create_token({"user": "admin"}),  # Generate JWT token
        "token_type": "bearer"   # Standard OAuth2 convention: tells the client
                                  # how to use the token (e.g. in an
                                  # "Authorization: Bearer <token>" header).
    }


# ----------------------------------------------------------------------------
# HOME ROUTE
# ----------------------------------------------------------------------------

# Handles GET requests to "/" (the root URL). Just a simple health-check
# / welcome message, useful for confirming the API is running.
@app.get("/")
def home():
    return {
        "message": "Blog API Started"
    }


# ----------------------------------------------------------------------------
# CREATE BLOG (PROTECTED ROUTE)
# ----------------------------------------------------------------------------

# response_model=schemas.BlogResponse tells FastAPI: "format the returned
# object according to this Pydantic schema" - this controls exactly which
# fields are sent back in the JSON response (hides internal/unwanted fields).
@app.post("/blogs", response_model=schemas.BlogResponse)
def create_blog(
    blog: schemas.BlogCreate,             # Incoming JSON body is validated
                                           # against the BlogCreate schema
                                           # (must have 'title' and 'content').
    db: Session = Depends(get_db),        # Injects a DB session using our
                                           # get_db() dependency above.
    user = Depends(verify_token)          # Runs verify_token() BEFORE this
                                           # route executes. If the token is
                                           # missing/invalid, it raises an
                                           # error and the route never runs.
                                           # This is what makes the route
                                           # "protected" (login required).
):
    # Create a new ORM object (in-memory Python object, not yet in the DB)
    new_blog = models.Blog(
        title = blog.title,
        content = blog.content
    )

    db.add(new_blog)     # Stage the new object to be inserted into the DB.
    db.commit()           # Actually execute the INSERT and save it permanently.
    db.refresh(new_blog)  # Reload the object from the DB so it includes
                           # auto-generated fields (like the new 'id').

    return new_blog       # FastAPI converts this ORM object into JSON
                           # using the BlogResponse schema.


# ----------------------------------------------------------------------------
# READ ALL BLOGS (WITH PAGINATION + SEARCH)
# ----------------------------------------------------------------------------

@app.get("/blogs")
def get_blogs(
    page: int = 1,                     # Which page of results to return (default: 1).
    limit: int = 5,                    # How many results per page (default: 5).
    search: str = Query(default=""),   # Optional search term from query string
                                        # e.g. /blogs?search=python
    db: Session = Depends(get_db)      # DB session injected as before.
):
    # Start building a query for all Blog rows (not executed yet).
    query = db.query(models.Blog)

    # If a search term was provided, filter titles containing it.
    # ilike() = case-insensitive LIKE match. f"%{search}%" means
    # "search" can appear anywhere within the title.
    if search:
        query = query.filter(models.Blog.title.ilike(f"%{search}%"))

    total = query.count()          # Count total matching rows (for pagination info).
    start = (page - 1) * limit     # Calculate how many rows to skip.
    blogs = query.offset(start).limit(limit).all()  # Fetch just this page's rows.

    return {
        "page": page,
        "limit": limit,
        "total": total,
        "data": blogs
    }


# ----------------------------------------------------------------------------
# READ ONE BLOG BY ID
# ----------------------------------------------------------------------------

@app.get("/blogs/{id}", response_model=schemas.BlogResponse)
def get_blog(id: int, db: Session = Depends(get_db)):
    # {id} in the route path becomes a function parameter automatically.
    # FastAPI also validates that it's an int, since we typed it as 'id: int'.
    blog = db.query(models.Blog).filter(models.Blog.id == id).first()

    if not blog:
        # If no blog was found with that id, return a proper 404 error
        # instead of crashing or returning an empty success response.
        raise HTTPException(status_code=404, detail="Blog not found")

    return blog


# ----------------------------------------------------------------------------
# UPDATE BLOG (PROTECTED ROUTE)
# ----------------------------------------------------------------------------

@app.put("/blogs/{id}", response_model=schemas.BlogResponse)
def update_blog(
    id: int,
    blog: schemas.BlogCreate,          # New data for the blog, validated by schema.
    db: Session = Depends(get_db),
    user = Depends(verify_token)       # Requires valid login token.
):
    existing_blog = db.query(models.Blog).filter(models.Blog.id == id).first()

    if not existing_blog:
        raise HTTPException(status_code=404, detail="Blog not found")

    # Update the existing ORM object's fields directly.
    existing_blog.title = blog.title
    existing_blog.content = blog.content

    db.commit()    # Save changes back to the database.

    return existing_blog


# ----------------------------------------------------------------------------
# DELETE BLOG (PROTECTED ROUTE)
# ----------------------------------------------------------------------------

@app.delete("/blogs/{id}")
def delete_blog(
    id: int,
    db: Session = Depends(get_db),
    user = Depends(verify_token)       # Requires valid login token.
):
    # Note: this returns a Query object, not the row itself (no .first() yet).
    blog = db.query(models.Blog).filter(models.Blog.id == id)

    if not blog.first():
        # .first() actually executes the query and fetches one row (or None).
        raise HTTPException(status_code=404, detail="Blog not found")

    blog.delete()   # Deletes the matching row(s) directly via the query.
    db.commit()      # Commit the deletion to the database.

    return {
        "message": "Blog deleted Successfully"
    }