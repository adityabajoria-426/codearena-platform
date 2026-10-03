CODE ARENA

Author: ADITYA BAJORIA



Code Arena is a PostgreSQL and Python based command-line coding platform inspired by HackerRank. It simulates a real-world system where developers can solve problems, participate in contests, practice assignments, and track their performance through a structured database-driven environment.



This project focuses on strong database design, real-world relationships, and complete backend functionality using SQL and Python CLI.



PROJECT OVERVIEW



Code Arena is designed to demonstrate how a coding platform works internally. It manages developers, questions, assignments, contests, companies, and job opportunities using a fully normalized relational database.



The Python CLI acts as an interface to interact with the database, allowing users to perform operations like adding developers, assigning problems, tracking progress, and generating reports.



FEATURES



Developer Management

Add, update, delete, and search developers

View complete developer profiles with skills, hobbies, and certificates



Profile and Skill Management

Manage developer profiles

Assign skills and track scores

Add and remove hobbies



Question and Testcase Management

Add coding questions

Assign difficulty levels and scores

Manage testcases for each question



Assignment System

Create assignments

Assign questions to assignments

Track developer progress and performance



Contest System

Create contests by admin or company

Track participation and performance

Generate leaderboard



Company and Job Management

Add companies

Associate contests with companies

Add job opportunities based on contests



Certificate System

Issue certificates to developers

Track rankings and achievements



Reports and Analytics

Top developers by score

Most popular skills

Highest salary offers

Assignment and contest insights



Admin Controls

Manage admins

Reset database

Track admin activities



Custom SQL Interface

Run custom SELECT queries directly



TECHNOLOGIES USED



Python

PostgreSQL

psycopg2



PROJECT STRUCTURE



CODE\_ARENA\_V2/



app/

contains main Python CLI application



sql/

contains DDL, dummy data, and query files



docs/

contains ER diagram, relational model, and documentation



screenshots/

contains CLI output images



README.md

project documentation



requirements.txt

dependencies



.gitignore

ignored files configuration



HOW TO RUN THE PROJECT



Install dependencies



pip install -r requirements.txt



Setup PostgreSQL



Create database named Code\_Arena



Run schema file

Run dummy data file



Run the application



python app/postgres\_project\_cli.py



Enter database credentials when prompted



DATABASE DESIGN



The project uses a fully normalized relational database with multiple entities such as:



Developer

Profile

Skill

Question

Assignment

Contest

Company

Job Information

Certificate



Relationships are implemented using foreign keys and junction tables.



KEY HIGHLIGHTS



Strong relational database design

Use of joins, aggregation, and constraints

Real-world simulation of coding platform

Fully functional CLI interface

Clean modular structure



FUTURE IMPROVEMENTS



Add GUI or web interface

Integrate code execution engine

Add authentication system

Improve reporting dashboard



SCREENSHOTS



(Add your images here inside screenshots folder and mention them)



Example:

Main Menu Interface

Add Developer Output

Query Results Display



CONCLUSION



Code Arena demonstrates how a complete coding platform backend works using PostgreSQL and Python. It highlights database design, query handling, and system-level thinking, making it a strong academic and practical project.

