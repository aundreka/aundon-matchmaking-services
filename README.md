# Aundon Matchmaking Services (Tkinter Desktop App)

## Overview
Aundon Matchmaking Services is a Python desktop application built using Tkinter. It allows users to create profiles, find matches, send messages, and manage their accounts locally.

The system simulates a matchmaking platform with core features such as likes, matches, messaging, and notifications. All data is stored locally using a CSV file.

## Features

Account Management
- Create a new account with an age restriction of 18 and above
- Log in using email and password
- Update account credentials
- Persistent local storage

Profile System
- View and edit profile details
- Fields include name, age, bio, location, profession, and interests
- Multi-select interests
- Activity logging

Matchmaking System
- Suggested matches based on shared interests
- Advanced search with filters:
  - Name
  - Location
  - Profession
  - Age range
  - Interests
- Like users and create matches when likes are mutual

Social Features
- View users who liked your profile
- View your matches
- Matching system based on mutual likes

Messaging System
- Send and receive messages
- Conversation history per user
- Inbox-style interface

Notifications
- Receive notifications for likes, matches, and messages
- Option to clear notifications

Activity Log
- Records actions such as profile updates, likes, matches, and messages

## Tech Stack

- Python 3.x
- Tkinter for GUI
- CSV for data storage
- JSON encoding for complex fields
- Object-Oriented Programming

## Project Structure
