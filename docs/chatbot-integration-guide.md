# Chatbot Integration Guide

This guide explains how to connect the frontend chatbot interface to your deployed RAG backend on Hugging Face.

## Configuration

### 1. Environment Variables

The chatbot component uses the following environment variable to connect to your backend:

- `REACT_APP_CHATBOT_BACKEND_URL`: The URL of your deployed Hugging Face backend

### 2. Setting up the Environment Variable

1. **For local development:**
   - Copy `.env.example` to `.env`
   - Update `REACT_APP_CHATBOT_BACKEND_URL` with your Hugging Face deployment URL
   - Example: `REACT_APP_CHATBOT_BACKEND_URL=https://your-username-physical-ai-rag.hf.space`

2. **For Vercel deployment:**
   - Add the environment variable in your Vercel project settings
   - Go to your project dashboard in Vercel
   - Navigate to Settings → Environment Variables
   - Add a new variable:
     - Key: `REACT_APP_CHATBOT_BACKEND_URL`
     - Value: Your Hugging Face deployment URL

### 3. Hugging Face Deployment URL

Your Hugging Face deployment URL typically follows this format:
```
https://<your-username>-<project-name>.hf.space
```

For example:
```
https://john-doe-physical-ai-rag.hf.space
```

### 4. Testing the Connection

After configuring the environment variable:

1. Redeploy your Vercel application
2. Open the website and click the chatbot icon in the bottom-right corner
3. Send a test message to verify the connection to your backend
4. Check browser developer tools for any network errors if the chatbot doesn't respond

## Troubleshooting

### Common Issues:

1. **CORS Errors:**
   - Make sure your FastAPI backend allows requests from your website's domain
   - The RAG backend should have CORS configured to allow your domain

2. **Network Errors:**
   - Verify that your Hugging Face deployment URL is correct
   - Check that the backend is properly deployed and running

3. **API Response Issues:**
   - Ensure the backend API endpoints match what the frontend expects
   - The chat endpoint should be at `/api/chat`

### Backend Requirements:

Your Hugging Face deployed backend should have the following endpoint:
- `POST /api/chat` - For sending messages and receiving responses

## Security Notes

- The chatbot connection uses standard HTTPS
- No sensitive information is stored in the frontend
- All API keys should remain on the backend server