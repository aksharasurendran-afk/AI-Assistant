import React, { createContext, useContext, useState, useEffect } from 'react';
import { authAPI } from '../services/api';

const AuthContext = createContext();

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    console.log('🔍 AuthProvider: Initializing...');
    const token = localStorage.getItem('access_token');
    console.log('🔍 AuthProvider: Stored token:', token ? 'EXISTS' : 'NOT_FOUND');
    
    if (token) {
      fetchUser();
    } else {
      setLoading(false);
    }
  }, []);

  const fetchUser = async () => {
    console.log('🔍 AuthProvider: Fetching user...');
    try {
      const response = await authAPI.getMe();
      console.log('✅ AuthProvider: User fetched successfully:', response.data);
      setUser(response.data);
    } catch (error) {
      console.error('❌ AuthProvider: Error fetching user:', error);
      console.error('❌ AuthProvider: Error details:', {
        message: error.message,
        response: error.response,
        status: error.response?.status,
        data: error.response?.data
      });
      localStorage.removeItem('access_token');
    } finally {
      setLoading(false);
    }
  };

  const login = async (credentials) => {
    console.log('🔍 AuthProvider: Starting login process...');
    console.log('🔍 AuthProvider: Credentials:', { email: credentials.email, password: '***' });
    
    try {
      console.log('🔍 AuthProvider: Making login API call...');
      const response = await authAPI.login(credentials);
      console.log('✅ AuthProvider: Login API response received:', response);
      
      const { access_token } = response.data;
      console.log('🔍 AuthProvider: Access token received:', access_token ? 'YES' : 'NO');
      
      localStorage.setItem('access_token', access_token);
      console.log('🔍 AuthProvider: Token stored in localStorage');
      
      console.log('🔍 AuthProvider: Fetching user data...');
      await fetchUser();
      console.log('✅ AuthProvider: Login process completed successfully');
      
      return { success: true };
    } catch (error) {
      console.error('❌ AuthProvider: Login failed:', error);
      console.error('❌ AuthProvider: Error details:', {
        message: error.message,
        response: error.response,
        status: error.response?.status,
        data: error.response?.data,
        config: error.config
      });
      
      return { 
        success: false, 
        error: error.response?.data?.detail || error.message || 'Login failed' 
      };
    }
  };

  const register = async (userData) => {
    console.log('🔍 AuthProvider: Starting registration process...');
    try {
      await authAPI.register(userData);
      console.log('✅ AuthProvider: Registration successful');
      return { success: true };
    } catch (error) {
      console.error('❌ AuthProvider: Registration failed:', error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Registration failed' 
      };
    }
  };

  const logout = () => {
    console.log('🔍 AuthProvider: Logging out...');
    localStorage.removeItem('access_token');
    setUser(null);
    console.log('✅ AuthProvider: Logout completed');
  };

  const value = {
    user,
    login,
    register,
    logout,
    loading,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};