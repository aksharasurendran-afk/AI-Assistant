# 🔧 Login Troubleshooting Guide

## ✅ Status Check

The AI Assistant application has been successfully fixed and is running properly:

- ✅ Backend API: Running at http://localhost:8100
- ✅ Frontend: Running at http://localhost:3000  
- ✅ Database: Connected to Supabase
- ✅ Authentication: Working properly

## 🔐 Default Login Credentials

A default admin user has been created for you:

**Email:** `admin@aiassistant.com`  
**Password:** `admin123`

## 🚀 How to Login

1. Open your browser and go to: http://localhost:3000
2. You should see the login page
3. Enter the credentials above
4. Click "Sign in"

## 🔍 If You Still Have Login Issues

### Issue 1: "Cannot connect to backend"
**Symptoms:** Frontend shows connection errors
**Solution:**
```bash
# Check if containers are running
docker ps

# Restart if needed
cd /home/sayone-229/Documents/AI-assistant
docker compose down
docker compose up -d
```

### Issue 2: "Invalid credentials"
**Symptoms:** Login fails with "Incorrect email or password"
**Solution:**
```bash
# Create a new user via command line
curl -X POST "http://localhost:8100/auth/register" \
     -H "Content-Type: application/json" \
     -d '{
       "email": "your-email@example.com",
       "username": "yourusername", 
       "password": "yourpassword"
     }'
```

### Issue 3: Frontend not loading
**Symptoms:** http://localhost:3000 not accessible
**Solution:**
```bash
# Check frontend container
docker logs ai-assistant-frontend-1

# Rebuild if needed
docker compose up --build frontend
```

### Issue 4: Backend API not accessible  
**Symptoms:** http://localhost:8100/health returns error
**Solution:**
```bash
# Check backend container
docker logs ai-assistant-backend-1

# Restart backend
docker compose restart backend
```

## 🔧 Advanced Troubleshooting

### Check Container Status
```bash
docker compose ps
```

### View All Logs
```bash
# Backend logs
docker logs ai-assistant-backend-1

# Frontend logs  
docker logs ai-assistant-frontend-1

# Database connectivity
curl http://localhost:8100/health
```

### Test API Directly
```bash
# Test registration
curl -X POST "http://localhost:8100/auth/register" \
     -H "Content-Type: application/json" \
     -d '{"email": "test@test.com", "username": "test", "password": "test123"}'

# Test login
curl -X POST "http://localhost:8100/auth/login" \
     -H "Content-Type: application/json" \
     -d '{"email": "test@test.com", "password": "test123"}'
```

### Reset Everything
If all else fails:
```bash
cd /home/sayone-229/Documents/AI-assistant

# Stop and remove everything
docker compose down -v

# Rebuild and restart
docker compose up --build -d

# Create default user again
python3 setup_default_user.py
```

## 🆘 Still Having Issues?

If you're still experiencing problems:

1. **Check browser console:** Open DevTools (F12) and look for JavaScript errors
2. **Check network tab:** See if API requests are failing
3. **Verify ports:** Make sure ports 3000 and 8100 are not used by other applications
4. **Try incognito mode:** Clear browser cache/cookies might help

## ✅ Successful Login Should Show:

After successful login, you should:
1. See a "Login successful!" toast message
2. Be redirected to the Dashboard page  
3. See the main navigation with Dashboard, Content, Chat, Database options

## 📞 Need More Help?

The application is properly configured and tested. The most common issue is simply not using the correct default credentials:

- **Email:** admin@aiassistant.com
- **Password:** admin123

Try these credentials first before troubleshooting further!