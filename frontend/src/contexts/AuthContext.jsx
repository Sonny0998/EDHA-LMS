import React, { createContext, useContext, useState, useEffect } from 'react';
import axios from 'axios';

const API_URL = process.env.REACT_APP_BACKEND_URL + '/api';

const AuthContext = createContext(null);

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [tenant, setTenant] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (token) {
      fetchCurrentUser();
    } else {
      setLoading(false);
    }
  }, [token]);

  const fetchCurrentUser = async () => {
    try {
      const response = await axios.get(`${API_URL}/auth/me`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setUser(response.data);
      
      // Fetch tenant if user has tenant_id
      if (response.data.tenant_id) {
        const tenantResponse = await axios.get(`${API_URL}/tenants/${response.data.tenant_id}`, {
          headers: { Authorization: `Bearer ${token}` }
        });
        setTenant(tenantResponse.data);
      }
    } catch (error) {
      console.error('Failed to fetch user:', error);
      logout();
    } finally {
      setLoading(false);
    }
  };

  const login = async (email, password, tenantSlug = null) => {
    try {
      const response = await axios.post(`${API_URL}/auth/login`, {
        email,
        password,
        tenant_slug: tenantSlug
      });
      
      const { access_token, user: userData, tenant: tenantData } = response.data;
      localStorage.setItem('token', access_token);
      setToken(access_token);
      setUser(userData);
      setTenant(tenantData);
      
      return { success: true };
    } catch (error) {
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Login failed' 
      };
    }
  };

  const signup = async (tenantData) => {
    try {
      const response = await axios.post(`${API_URL}/auth/signup-school`, tenantData);
      
      const { tokens, admin, tenant: tenantData2 } = response.data;
      localStorage.setItem('token', tokens.access_token);
      setToken(tokens.access_token);
      setUser(admin);
      setTenant(tenantData2);
      
      return { success: true };
    } catch (error) {
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Signup failed' 
      };
    }
  };

  const logout = () => {
    localStorage.removeItem('token');
    setToken(null);
    setUser(null);
    setTenant(null);
  };

  const value = {
    user,
    tenant,
    token,
    loading,
    login,
    signup,
    logout,
    isAuthenticated: !!token && !!user
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
