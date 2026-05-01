# SmartSched - Enterprise Productivity Platform

[![Django](https://img.shields.io/badge/Django-6.0.4-green.svg)](https://djangoproject.com/)
[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://python.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://docker.com/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

SmartSched is a comprehensive, enterprise-grade productivity and task management platform built with Django. It features advanced security, encrypted data storage, role-based access control, intelligent scheduling algorithms, and production-ready deployment capabilities.

## love�� Key Features

### 🔐 Advanced Security & Authentication
- **Two-Factor Authentication (2FA)**: Optional TOTP-based 2FA for enhanced account security
- **Account Lockout Protection**: Automatic account locking after failed login attempts
- **IP Address Tracking**: Login monitoring and suspicious activity detection
- **Enhanced Password Policies**: Strong password requirements with complexity validation
- **Session Security**: Secure cookies, CSRF protection, and HTTPS enforcement
- **Security Headers**: Comprehensive security middleware with XSS protection and content sniffing prevention

### 🔒 Data Encryption & Privacy
- **Field-Level Encryption**: Automatic encryption/decryption of sensitive database fields
- **Backup Encryption**: Secure, user-specific encrypted backups with cryptographic protection
- **Data Privacy**: Enterprise-grade data protection and compliance features
- **Encrypted Storage**: All sensitive user data protected with industry-standard cryptography

### 👥 Role-Based Access Control (RBAC)
- **User Roles**: Regular User, Premium User, and Administrator roles
- **Granular Permissions**: Role-based feature access and functionality restrictions
- **Access Management**: Secure user management with role assignment capabilities
- **Permission Framework**: Extensible permission system for future enhancements

### 💾 Automated Backup & Recovery
- **Scheduled Backups**: Automated encrypted backups of user data and configurations
- **Backup Management**: View, download, and restore encrypted backups through web interface
- **Data Recovery**: Easy restoration procedures with data integrity verification
- **Retention Policies**: Automatic cleanup of old backups with configurable retention periods

### love�� Intelligent Scheduling Engine
- **Conflict Avoidance**: Smart scheduling that prevents meeting and task conflicts
- **Energy-Aware Planning**: Optimized task scheduling based on peak productivity periods
- **Meeting Integration**: Automatic scheduling that respects existing meeting commitments
- **Priority-Based Scheduling**: Intelligent task prioritization and deadline management

### 🗄️ Database Optimization & Performance
- **Comprehensive Indexing**: Strategic database indexes for optimal query performance
- **Redis Caching**: High-performance in-memory caching with fallback support
- **Query Optimization**: Efficient database queries and relationship management
- **Performance Monitoring**: Built-in performance tracking and optimization features

### love��️ Cloud Deployment & Scalability
- **Docker Containerization**: Production-ready containerized deployment
- **Nginx Load Balancing**: High-performance reverse proxy with load distribution
- **Microservices Architecture**: Scalable multi-service setup with Redis and PostgreSQL
- **Horizontal Scaling**: Ready for distributed deployment and auto-scaling

### 🔄 Background Processing & Automation
- **Celery Integration**: Asynchronous task processing for improved performance
- **Scheduled Tasks**: Automated backup, notifications, and maintenance operations
- **Task Queues**: Distributed task processing with worker management
- **Background Jobs**: Non-blocking operations for better user experience

## 🛠️ Technical Stack

### Backend Framework
- **Django 6.0.4**: High-level Python web framework
- **Python 3.11+**: Modern Python with performance optimizations
- **Django REST Framework**: API development capabilities

### Database & Caching
- **PostgreSQL**: Production database with advanced features
- **Redis**: High-performance caching and session storage
- **SQLite**: Development database with production parity

### Security & Encryption
- **Cryptography Library**: Industry-standard encryption algorithms
- **Django Security**: Comprehensive security middleware
- **SSL/TLS**: HTTPS encryption and secure communications

### Background Processing
- **Celery**: Distributed task queue system
- **Redis**: Message broker for Celery
- **Celery Beat**: Scheduled task management

### Deployment & Infrastructure
- **Docker**: Containerization platform
- **Docker Compose**: Multi-container orchestration
- **Nginx**: Web server and reverse proxy
- **Gunicorn**: WSGI HTTP server for production

### Development Tools
- **Django Debug Toolbar**: Development debugging and profiling
- **Whitenoise**: Static file serving for production
- **Python Decouple**: Environment variable management

## 🚀 Quick Start

### Prerequisites
- Python 3.11 or higher
- Docker and Docker Compose (for production deployment)
- PostgreSQL (optional, SQLite for development)

### Development Setup

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd smartsched
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

   > Tip: Installed packages are saved inside `.venv`, so you only need to install once. After that, use the provided shortcut scripts to run the server without reinstalling.

4. **Run migrations:**
   ```bash
   python manage.py migrate
   ```

5. **Create superuser:**
   ```bash
   python manage.py createsuperuser
   ```

6. **Seed demo data (optional):**
   ```bash
   python manage.py seed_demo
   ```

7. **Start development server:**
   ```bash
   python manage.py runserver
   ```

   Or use the convenient Windows shortcut from the project root:
   ```powershell
   .\runserver.bat
   ```

   Once the server is running, open the browser directly with:
   ```powershell
   .\open_browser.bat
   ```

   In VS Code, you can also use:
   - Command Palette → Run Task → **Run Django Server**
   - Run and Debug → **Django: Run Server**

8. **Access the application:**
   - Web Interface: http://127.0.0.1:8000
   - Admin Panel: http://127.0.0.1:8000/admin
   - Health Check: http://127.0.0.1:8000/health

## 🐳 Production Deployment

### One-Command Deployment

1. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your production settings
   ```

2. **Deploy with Docker:**
   ```bash
   # Linux/Mac
   chmod +x deploy.sh
   ./deploy.sh

   # Windows
   .\deploy.bat
   ```

3. **Monitor deployment:**
   ```bash
   # Linux/Mac
   ./monitor.sh

   # Windows
   .\monitor.bat
   ```

### Manual Docker Deployment

```bash
# Build and start services
docker-compose up -d --build

# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser
docker-compose exec web python manage.py createsuperuser

# Collect static files
docker-compose exec web python manage.py collectstatic --noinput
```

### Environment Configuration

Create a `.env` file with the following variables:

```bash
# Django Core Settings
SECRET_KEY=your-production-secret-key-here-change-this-to-something-very-long-and-random
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com,localhost,127.0.0.1

# Database Configuration
DB_NAME=smartsched
DB_USER=smartsched
DB_PASSWORD=your-secure-database-password

# Redis Configuration
REDIS_URL=redis://localhost:6379

# Encryption Keys
ENCRYPTION_KEY=your-32-character-encryption-key-here

# Email Configuration
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# Security Settings
SECURE_SSL_REDIRECT=True
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=True
SECURE_HSTS_PRELOAD=True
SECURE_BROWSER_XSS_FILTER=True
SECURE_CONTENT_TYPE_NOSNIFF=True
```

## 📊 Features by User Role

### 👤 Regular Users
- love�� Task management with smart scheduling
- love�� Goal tracking with progress monitoring
- love�� Meeting scheduling and conflict avoidance
- love�� Basic productivity analytics
- love�� Manual backup and restore
- love�� Standard security features

### love�� Premium Users
- love�� All Regular User features
- love�� Advanced analytics and insights
- love�� Priority-based scheduling algorithms
- love�� Enhanced reporting and statistics
- love�� Automated backup scheduling
- love�� Premium support access

### 👑 Administrators
- love�� All Premium User features
- love�� User management and role assignment
- love�� System-wide analytics and reporting
- love�� Backup management and monitoring
- love�� Security monitoring and alerts
- love�� System configuration and maintenance

## 🔧 Management Commands

### Django Management Commands

```bash
# Database operations
python manage.py migrate                    # Run database migrations
python manage.py makemigrations            # Create new migrations
python manage.py dbshell                   # Access database shell

# User management
python manage.py createsuperuser           # Create admin user
python manage.py changepassword <username> # Change user password

# Data management
python manage.py seed_demo                 # Seed demo data
python manage.py auto_backup               # Create encrypted backup

# Static files
python manage.py collectstatic             # Collect static files
python manage.py collectstatic --clear     # Clear and collect static files
```

### Docker Management

```bash
# Service management
docker-compose up -d              # Start all services
docker-compose down               # Stop all services
docker-compose restart            # Restart all services
docker-compose logs -f            # View logs

# Scaling
docker-compose up -d --scale web=3  # Scale web service to 3 instances

# Maintenance
docker-compose exec web python manage.py shell  # Access Django shell
docker-compose exec db psql -U smartsched        # Access database
```

### Celery Management

```bash
# Worker management
docker-compose exec celery_worker celery inspect active    # Active tasks
docker-compose exec celery_worker celery inspect scheduled # Scheduled tasks

# Beat management
docker-compose exec celery_beat celery beat --loglevel=info
```

## 📈 Monitoring & Maintenance

### Health Checks
- **Application Health**: `http://yourdomain.com/health/`
- **Service Status**: Use monitoring scripts
- **Database Connectivity**: Built-in connection monitoring

### Automated Backups
```bash
# Manual backup
./backup.sh  # Linux/Mac
.\backup.bat # Windows

# Automated backup (add to crontab)
0 2 * * * /path/to/smartsched/backup.sh
```

### System Monitoring
```bash
# View all logs
docker-compose logs -f

# Monitor specific service
docker-compose logs -f web
docker-compose logs -f celery_worker

# System resources
docker stats
```

### Performance Monitoring
- **Database Queries**: Django Debug Toolbar (development)
- **Cache Performance**: Redis monitoring
- **Application Metrics**: Health check endpoints
- **Error Tracking**: Django logging configuration

## 🔒 Security Configuration

### Production Security Settings
```python
# settings.py key security configurations
DEBUG = False
SECRET_KEY = os.environ.get('SECRET_KEY')
ALLOWED_HOSTS = ['yourdomain.com']

# HTTPS and Security Headers
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True

# Session Security
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
```

### Data Encryption
- **Field Encryption**: Sensitive fields automatically encrypted
- **Backup Encryption**: All backups encrypted with user-specific keys
- **Key Management**: Secure key storage and rotation

### Access Control
- **Role-Based Permissions**: Granular access control
- **IP Whitelisting**: Optional IP-based access restrictions
- **Audit Logging**: Comprehensive user activity logging

## 🚀 Scaling & Performance

### Horizontal Scaling
```yaml
# docker-compose.yml scaling configuration
services:
  web:
    scale: 3  # Run 3 instances of web service

  celery_worker:
    scale: 2  # Run 2 Celery workers
```

### Database Scaling
- **Read Replicas**: Configure PostgreSQL read replicas
- **Connection Pooling**: Optimize database connections
- **Query Optimization**: Monitor and optimize slow queries

### Caching Strategy
- **Redis Clusters**: Scale Redis for high availability
- **Cache Partitioning**: Distribute cache across multiple instances
- **Cache Warming**: Pre-populate frequently accessed data

## 🔄 API Reference

### REST API Endpoints
- `GET /health/` - Health check endpoint
- `GET /api/tasks/` - Task management
- `GET /api/goals/` - Goal tracking
- `GET /api/meetings/` - Meeting scheduling
- `POST /api/backup/` - Create backup

### Authentication
- **Session Authentication**: Django session-based auth
- **Token Authentication**: API token support
- **Two-Factor Authentication**: TOTP-based 2FA

## 🐛 Troubleshooting

### Common Issues

**Database Connection Issues:**
```bash
# Check database connectivity
docker-compose exec db pg_isready -U smartsched -d smartsched

# Reset database
docker-compose exec web python manage.py migrate --run-syncdb
```

**Redis Connection Issues:**
```bash
# Check Redis connectivity
docker-compose exec redis redis-cli ping

# Clear Redis cache
docker-compose exec redis redis-cli FLUSHALL
```

**Static Files Issues:**
```bash
# Collect static files
docker-compose exec web python manage.py collectstatic --clear

# Restart web service
docker-compose restart web nginx
```

**Celery Task Issues:**
```bash
# Check active tasks
docker-compose exec celery_worker celery inspect active

# Restart Celery services
docker-compose restart celery_worker celery_beat
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines
- Follow PEP 8 style guidelines
- Write comprehensive tests
- Update documentation
- Ensure security best practices

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Django Framework for the robust web framework
- PostgreSQL for reliable database management
- Redis for high-performance caching
- Docker for containerization excellence
- The open-source community for invaluable tools and libraries

## 📞 Support

- **Documentation**: This README and inline code documentation
- **Issues**: GitHub Issues for bug reports and feature requests
- **Discussions**: GitHub Discussions for questions and community support
- **Security**: security@smartsched.com for security-related concerns

---

**Built with love��️ for productivity enthusiasts worldwide**

