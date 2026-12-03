# GarageConnect AI

A multi-agent garage management system built with **LangGraph**, **ChromaDB**, **FastAPI**, **Pydantic v2**, and a **Telegram chatbot**. Designed for one independent automobile garage in India. Handles customer enquiries, bookings, owner approvals, inventory, work orders, quotations, invoices, and business analytics.

![Python](https://img.shields.io/badge/python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)
![LangGraph](https://img.shields.io/badge/LangGraph-0.2-purple)
![ChromaDB](https://img.shields.io/badge/ChromaDB-0.5-orange)
![Tests](https://img.shields.io/badge/tests-20%20passed-brightgreen)

---

## Table of contents

1. [Features](#features)
2. [Architecture](#architecture)
3. [Technology stack](#technology-stack)
4. [Project structure](#project-structure)
5. [Requirements](#requirements)
6. [Setup (Windows + Anaconda)](#setup-windows--anaconda)
7. [Environment variables](#environment-variables)
8. [Running the system](#running-the-system)
9. [Interfaces](#interfaces)
10. [Business workflows](#business-workflows)
11. [API reference](#api-reference)
12. [Testing](#testing)
13. [Known limitations](#known-limitations)
14. [Security notes](#security-notes)
15. [Troubleshooting](#troubleshooting)
16. [License](#license)

---

## Features

**Customer-facing**
- Natural-language Telegram chatbot
- Service and price enquiries grounded in real database records
- Spare-parts availability checks
- Appointment booking (always created as PENDING — never auto-confirmed)
- Repair progress tracking
- FAQ answers (hours, address, policies)

**Owner-facing**
- Secure Telegram commands for approval, rejection, inventory, revenue
- Browser dashboard at `/ui` with KPIs, pending approvals, invoices, and an AI chat
- FastAPI endpoints for programmatic access
- JWT authentication with bcrypt-hashed password

**Backend**
- LangGraph supervisor routing to 7 specialist agents
- ChromaDB persistent vector store (13 collections)
- Reference validation at the application layer
- Console-only logging with secret redaction
- Realistic Indian-rupee demo data

**Business workflows**
- Booking → Owner approval → Work order → Progress → Quotation → Invoice → Payment
- Inventory stock checks and low-stock alerts
- Revenue, conversion, and returning-customer analytics

---

## Architecture
