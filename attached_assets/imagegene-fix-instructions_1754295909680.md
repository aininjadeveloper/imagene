# Complete Fix for ImageGene User Authentication

## Problem
ImageGene is showing default placeholder text "data-component-name" and "user@sukusuku.ai" instead of the actual user details from the main sukusuku.ai website.

## Solution
Replace the user authentication handling in your ImageGene app with the following code:

## 1. Update your main authentication handler (likely in a component like UserProfile.jsx or App.jsx):

```javascript
// Add this at the top of your component file
import { useState, useEffect } from 'react';

// JWT token decoder function
function decodeJWT(token) {
  try {
    const base64Url = token.split('.')[1];
    const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
    const jsonPayload = decodeURIComponent(atob(base64).split('').map(function(c) {
      return '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2);
    }).join(''));
    return JSON.parse(jsonPayload);
  } catch (error) {
    console.error('Error decoding JWT:', error);
    return null;
  }
}

// Add this to your main component (App.jsx or similar)
const [userInfo, setUserInfo] = useState({
  email: 'user@sukusuku.ai',
  firstName: 'User',
  lastName: '',
  penoraCredits: 0,
  imagegeneCredits: 50,
  profileImageUrl: null
});

useEffect(() => {
  // Check URL parameters first
  const urlParams = new URLSearchParams(window.location.search);
  const token = urlParams.get('token');
  
  if (token) {
    // Decode JWT token from sukusuku.ai
    const decoded = decodeJWT(token);
    if (decoded) {
      setUserInfo({
        email: decoded.email || 'user@sukusuku.ai',
        firstName: decoded.firstName || 'User',
        lastName: decoded.lastName || '',
        penoraCredits: decoded.penoraCredits || 100,
        imagegeneCredits: decoded.imagegeneCredits || 50,
        profileImageUrl: decoded.profileImageUrl || null
      });
      
      // Store token for future use
      sessionStorage.setItem('sukusuku_auth_token', token);
      sessionStorage.setItem('sukusuku_user_data', JSON.stringify(decoded));
    }
  } else {
    // Check sessionStorage for existing data
    const storedToken = sessionStorage.getItem('sukusuku_auth_token');
    const storedUserData = sessionStorage.getItem('sukusuku_user_data');
    
    if (storedToken && storedUserData) {
      try {
        const userData = JSON.parse(storedUserData);
        setUserInfo({
          email: userData.email || 'user@sukusuku.ai',
          firstName: userData.firstName || 'User',
          lastName: userData.lastName || '',
          penoraCredits: userData.penoraCredits || 100,
          imagegeneCredits: userData.imagegeneCredits || 50,
          profileImageUrl: userData.profileImageUrl || null
        });
      } catch (error) {
        console.error('Error parsing stored user data:', error);
      }
    }
  }
}, []);
```

## 2. Update your user display components:

```javascript
// Replace wherever you show user email with:
{userInfo.email}

// Replace wherever you show user name with:
{userInfo.firstName} {userInfo.lastName}

// Replace wherever you show credits with:
{userInfo.imagegeneCredits} credits

// For user avatar/profile image:
{userInfo.profileImageUrl ? (
  <img src={userInfo.profileImageUrl} alt="Profile" className="w-8 h-8 rounded-full" />
) : (
  <div className="w-8 h-8 rounded-full bg-red-500 flex items-center justify-center text-white text-sm">
    {userInfo.firstName?.[0]}{userInfo.lastName?.[0]}
  </div>
)}
```

## 3. Update your dropdown/profile menu component:

```javascript
// Replace the dropdown content with:
<div className="dropdown-menu">
  <div className="px-4 py-2 border-b">
    <p className="font-medium text-gray-900">{userInfo.firstName} {userInfo.lastName}</p>
    <p className="text-sm text-gray-500">{userInfo.email}</p>
    <p className="text-sm text-purple-600">{userInfo.imagegeneCredits} credits</p>
  </div>
  <button className="w-full text-left px-4 py-2 hover:bg-gray-100">
    Profile
  </button>
  <button className="w-full text-left px-4 py-2 hover:bg-gray-100">
    Buy Credits
  </button>
  <button className="w-full text-left px-4 py-2 hover:bg-gray-100">
    All Apps
  </button>
  <button className="w-full text-left px-4 py-2 hover:bg-gray-100 text-red-600">
    Sign Out
  </button>
</div>
```

## 4. Complete component example:

```javascript
import React, { useState, useEffect } from 'react';

function UserProfile() {
  const [userInfo, setUserInfo] = useState({
    email: 'user@sukusuku.ai',
    firstName: 'User',
    lastName: '',
    penoraCredits: 0,
    imagegeneCredits: 50,
    profileImageUrl: null
  });

  // JWT decoder function
  function decodeJWT(token) {
    try {
      const base64Url = token.split('.')[1];
      const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
      const jsonPayload = decodeURIComponent(atob(base64).split('').map(function(c) {
        return '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2);
      }).join(''));
      return JSON.parse(jsonPayload);
    } catch (error) {
      console.error('Error decoding JWT:', error);
      return null;
    }
  }

  useEffect(() => {
    // Check URL parameters first
    const urlParams = new URLSearchParams(window.location.search);
    const token = urlParams.get('token');
    
    if (token) {
      console.log('Token received:', token);
      // Decode JWT token from sukusuku.ai
      const decoded = decodeJWT(token);
      console.log('Decoded user data:', decoded);
      
      if (decoded) {
        setUserInfo({
          email: decoded.email || 'user@sukusuku.ai',
          firstName: decoded.firstName || 'User',
          lastName: decoded.lastName || '',
          penoraCredits: decoded.penoraCredits || 100,
          imagegeneCredits: decoded.imagegeneCredits || 50,
          profileImageUrl: decoded.profileImageUrl || null
        });
        
        // Store for future use
        sessionStorage.setItem('sukusuku_auth_token', token);
        sessionStorage.setItem('sukusuku_user_data', JSON.stringify(decoded));
      }
    } else {
      // Check sessionStorage for existing data
      const storedUserData = sessionStorage.getItem('sukusuku_user_data');
      if (storedUserData) {
        try {
          const userData = JSON.parse(storedUserData);
          setUserInfo({
            email: userData.email || 'user@sukusuku.ai',
            firstName: userData.firstName || 'User',
            lastName: userData.lastName || '',
            penoraCredits: userData.penoraCredits || 100,
            imagegeneCredits: userData.imagegeneCredits || 50,
            profileImageUrl: userData.profileImageUrl || null
          });
        } catch (error) {
          console.error('Error parsing stored user data:', error);
        }
      }
    }
  }, []);

  return (
    <div className="user-profile">
      {/* User display */}
      <div className="flex items-center space-x-2">
        {userInfo.profileImageUrl ? (
          <img src={userInfo.profileImageUrl} alt="Profile" className="w-8 h-8 rounded-full" />
        ) : (
          <div className="w-8 h-8 rounded-full bg-red-500 flex items-center justify-center text-white text-sm">
            {userInfo.firstName?.[0]}{userInfo.lastName?.[0]}
          </div>
        )}
        <span className="text-white font-medium">{userInfo.firstName}</span>
        <span className="text-purple-400">{userInfo.imagegeneCredits} credits</span>
      </div>
    </div>
  );
}

export default UserProfile;
```

## 5. Debug logs (add these temporarily to verify data is being received):

```javascript
// Add these console.log statements to debug:
console.log('URL params:', window.location.search);
console.log('Token from URL:', new URLSearchParams(window.location.search).get('token'));
console.log('Decoded user info:', userInfo);
```

## Instructions:
1. Find your main user profile/authentication component in ImageGene
2. Replace the current user handling code with the code above
3. Update all references to user data to use the `userInfo` state
4. Test by accessing ImageGene through sukusuku.ai
5. Check browser console for any error messages

This will properly decode the JWT token sent from sukusuku.ai and display the correct user information including name, email, and credit balance.