# 🥬 VeggieConnect – Real-World Vegetable Ordering Platform

A real-world full-stack web application designed to digitize local vegetable shop operations. VeggieConnect enables customers to browse fresh vegetables, place online orders, and choose between home delivery and store pickup.

## 🚀 Live Application

- **Live Website:** [Add your AWS EC2 public URL]
- **Admin Dashboard:** [Add your AWS EC2 public URL]/admin

## ✨ Features

### Customer Features
- Browse vegetables with prices and availability.
- Add products to cart and manage quantities.
- Place vegetable orders online.
- Choose home delivery or store pickup.
- Cash payment option.
- Track order status.

### Admin Features
- Secure admin login.
- Add, update, and manage products.
- Manage product prices and stock availability.
- View and process customer orders.
- Update order statuses.
- Monitor sales and dashboard statistics.

## 🛠️ Tech Stack

| Category | Technologies |
|---|---|
| Frontend | React.js, JavaScript, CSS |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| Cloud Hosting | AWS EC2, Ubuntu |
| Web Server | Nginx |
| API | REST APIs |

## 🏗️ Architecture

1. React.js provides the customer and admin interfaces.
2. Nginx serves the frontend and forwards API requests to FastAPI.
3. FastAPI handles business logic and REST API requests.
4. PostgreSQL stores customer, product, and order information.
5. AWS EC2 hosts the application and backend services.

## ⚙️ Local Setup

### 1. Clone the repository
```bash
git clone https://github.com/vavillakrishnaveni/VeggieConnect.git
cd VeggieConnect
```

### 2. Backend Setup
```bash
cd backend
python -m venv venv
```

Activate the virtual environment on Windows:
```cmd
venv\Scripts\activate
```

Install dependencies:
```bash
pip install -r requirements.txt
```

Configure your environment variables using `.env.example`, then start the backend:
```bash
uvicorn main:app --reload
```

### 3. Frontend Setup

Open another terminal and navigate to the frontend directory.

```bash
npm install
npm run dev
```

## ☁️ Deployment

The application is deployed on AWS EC2 using Ubuntu and Nginx. The FastAPI backend runs as a systemd service, allowing it to operate in the background.

## 🎯 Project Objective

To provide a convenient online ordering experience for local vegetable shops while simplifying inventory management and order processing through a centralized admin dashboard.

## 👩‍💻 Developer

**Vavilla Krishnaveni**

- GitHub: https://github.com/vavillakrishnaveni
- LinkedIn: https://linkedin.com/in/krishnaveni-vavilla-b613b528a
