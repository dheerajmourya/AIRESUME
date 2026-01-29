from sqlalchemy import Column, Integer, String, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class CV(Base):
    __tablename__ = "cv"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)

    # Personal Details
    full_name = Column(String)
    job_title = Column(String)
    phone = Column(String)
    email = Column(String)
    location = Column(String)
    summary = Column(Text)

    # Relationships
    experiences = relationship("Experience", back_populates="cv", cascade="all, delete")
    education = relationship("Education", back_populates="cv", cascade="all, delete")
    skills = relationship("Skill", back_populates="cv", cascade="all, delete")
    certifications = relationship("Certification", back_populates="cv", cascade="all, delete")


class Experience(Base):
    __tablename__ = "experience"

    id = Column(Integer, primary_key=True)
    cv_id = Column(Integer, ForeignKey("cv.id"))
    job_title = Column(String)   
    company = Column(String)
    start_date = Column(String)
    end_date = Column(String)
    description = Column(Text)

    cv = relationship("CV", back_populates="experiences")


class Education(Base):
    __tablename__ = "education"

    id = Column(Integer, primary_key=True)
    cv_id = Column(Integer, ForeignKey("cv.id"))
    school = Column(String)
    degree = Column(String)
    start_year = Column(String)
    end_year = Column(String)

    cv = relationship("CV", back_populates="education")


class Skill(Base):
    __tablename__ = "skills"

    id = Column(Integer, primary_key=True)
    cv_id = Column(Integer, ForeignKey("cv.id"))
    skill_name = Column(String)

    cv = relationship("CV", back_populates="skills")


class Certification(Base):
    __tablename__ = "certifications"

    id = Column(Integer, primary_key=True)
    cv_id = Column(Integer, ForeignKey("cv.id"))
    title = Column(String)
    issuer = Column(String)

    cv = relationship("CV", back_populates="certifications")
