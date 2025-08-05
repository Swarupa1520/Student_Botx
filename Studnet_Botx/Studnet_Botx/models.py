from db import db
import numpy as np
from datetime import datetime

class Student(db.Model):
    __tablename__ = 'student'
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    middle_name = db.Column(db.String(50))
    last_name = db.Column(db.String(50), nullable=False)
    phone_number = db.Column(db.String(15), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    branch = db.Column(db.String(50), nullable=False)
    password = db.Column(db.String(200), nullable=False)

class Admin(db.Model):
    __tablename__ = 'admin'
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)  # First Name
    last_name = db.Column(db.String(100), nullable=False)   # Last Name
    email = db.Column(db.String(255), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)

    def __repr__(self):
        return f'<Admin {self.email}>'

class CGPA(db.Model):
    __tablename__ = 'cgpa'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    semester = db.Column(db.Integer, nullable=False)
    cgpa = db.Column(db.Float, nullable=False)

    student = db.relationship('Student', backref=db.backref('cgpas', lazy=True))

class Attendance(db.Model):
    __tablename__ = 'attendance'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    percentage = db.Column(db.Float, nullable=False)

    student = db.relationship('Student', backref=db.backref('attendances', lazy=True))

class Parent(db.Model):
    __tablename__ = 'parents'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False, unique=True)
    email = db.Column(db.String(100), nullable=False, unique=True)
    face_image_url = db.Column(db.String(255), nullable=False)

    student = db.relationship('Student', backref=db.backref('parents', lazy=True))

    def __init__(self, student_id, email, face_image_url):
        self.student_id = student_id
        self.email = email
        self.face_image_url = face_image_url

    def to_dict(self):
        return {
            "student_id": self.student_id,
            "email": self.email,
            "face_image_url": self.face_image_url
        }

class ExtracurricularActivity(db.Model):
    __tablename__ = 'extracurricular_activities'

    activity_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id', ondelete='CASCADE'), nullable=False)
    activity_name = db.Column(db.String(255), nullable=False)
    achievement_details = db.Column(db.Text, nullable=True)
    participation_date = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    student = db.relationship('Student', backref=db.backref('activities', lazy=True, cascade="all, delete-orphan"))

    def __init__(self, student_id, activity_name, achievement_details=None, participation_date=None):
        self.student_id = student_id
        self.activity_name = activity_name
        self.achievement_details = achievement_details
        self.participation_date = participation_date

    def to_dict(self):
        """Convert object to dictionary format for JSON responses"""
        return {
            "activity_id": self.activity_id,
            "student_id": self.student_id,
            "activity_name": self.activity_name,
            "achievement_details": self.achievement_details,
            "participation_date": self.participation_date.strftime("%Y-%m-%d") if self.participation_date else None,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S")
        }

class PlacementCoordinator(db.Model):
    __tablename__ = "placement_co_ordinator"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    branch_name = db.Column(db.String(50), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    section = db.Column(db.String(50), nullable=False)
    phone_number = db.Column(db.String(15), unique=True, nullable=False)

    def __repr__(self):
        return f"<PlacementCoordinator {self.name} ({self.branch_name} - {self.section})>"