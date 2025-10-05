#!/usr/bin/env python3
"""
Setup script to create a default admin user for the AI Assistant application.
Run this after the containers are up to create a test user.
"""
import requests
import json

API_BASE = "http://localhost:8000"

def create_default_user():
    """Create a default admin user for testing"""
    
    print("🚀 Setting up default user for AI Assistant...")
    
    # Test if API is accessible
    try:
        health_response = requests.get(f"{API_BASE}/health")
        if health_response.status_code == 200:
            print("✅ Backend API is accessible")
        else:
            print("❌ Backend API is not accessible")
            return False
    except Exception as e:
        print(f"❌ Cannot connect to backend API: {e}")
        return False
    
    # Create default user
    user_data = {
        "email": "admin@aiassistant.com",
        "username": "admin",
        "password": "admin123"
    }
    
    try:
        register_response = requests.post(
            f"{API_BASE}/auth/register",
            json=user_data,
            headers={"Content-Type": "application/json"}
        )
        
        if register_response.status_code == 200:
            print("✅ Default admin user created successfully!")
            print(f"   Email: {user_data['email']}")
            print(f"   Password: {user_data['password']}")
            print("\n🌐 You can now login at: http://localhost:3000")
            return True
        elif register_response.status_code == 400:
            error_detail = register_response.json().get('detail', 'Unknown error')
            if 'already registered' in error_detail:
                print("ℹ️  Default admin user already exists")
                print(f"   Email: {user_data['email']}")
                print(f"   Password: {user_data['password']}")
                print("\n🌐 You can login at: http://localhost:3000")
                return True
            else:
                print(f"❌ Failed to create user: {error_detail}")
                return False
        else:
            print(f"❌ Failed to create user: {register_response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error creating user: {e}")
        return False

def test_login():
    """Test login with the default user"""
    
    login_data = {
        "email": "admin@aiassistant.com",
        "password": "admin123"
    }
    
    try:
        login_response = requests.post(
            f"{API_BASE}/auth/login",
            json=login_data,
            headers={"Content-Type": "application/json"}
        )
        
        if login_response.status_code == 200:
            print("✅ Login test successful!")
            token_data = login_response.json()
            print(f"   Token received: {token_data['access_token'][:50]}...")
            return True
        else:
            print(f"❌ Login test failed: {login_response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing login: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("AI Assistant - Default User Setup")
    print("=" * 60)
    
    if create_default_user():
        print("\n" + "=" * 40)
        print("Testing login...")
        test_login()
        
        print("\n" + "=" * 60)
        print("🎉 Setup completed successfully!")
        print("=" * 60)
        print("\n📝 Next Steps:")
        print("1. Open http://localhost:3000 in your browser")
        print("2. Login with:")
        print("   Email: admin@aiassistant.com")
        print("   Password: admin123")
        print("3. Start using the AI Assistant!")
        print("\n" + "=" * 60)
    else:
        print("\n❌ Setup failed. Please check the backend is running.")