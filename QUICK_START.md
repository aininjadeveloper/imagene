# ImageGene - Quick Start Guide

## ✅ All Fixes Applied Successfully!

### What Was Fixed:

1. **Added Missing Endpoint**: `/api/remove-bg` (1 KU credit)
2. **Fixed Credit Deductions**: Removed duplicate deductions in 5 endpoints
3. **Standardized Costs**: All 9 tools now have consistent credit costs
4. **Database Sync**: Credits now properly sync between session and database
5. **Error Handling**: Proper 402 responses for insufficient credits

---

## 🚀 Running the Application

### 1. Activate Virtual Environment
```powershell
.venv\Scripts\activate
```

### 2. Install Dependencies (fast + correct)
```powershell
python -m pip install --upgrade pip
pip install -e .
```

Optional (only if you plan to use local Diffusers right now):
```powershell
pip install diffusers==0.26.3 transformers==4.44.2 accelerate==0.27.0
```

### 3. Set Environment Variables
Create a `.env` file with:
```
SESSION_SECRET=dev-secret
DATABASE_URL=sqlite:///imagegene.db
# Add other required environment variables if needed
```

### 4. Run the Application
```powershell
python main.py
```

The app will start on `http://localhost:5000`

---

## 📊 Credit System Overview

### Standardized Credit Costs:
| Tool | Cost (KU) | Endpoint |
|------|-----------|----------|
| Generate | 3 | `/api/generate` |
| Image-to-Image | 2 | `/api/img2img` |
| Remove Background | 1 | `/api/remove-bg` ⭐ NEW |
| Upscale | 2 | `/api/upscale` |
| Face Restore | 1 | `/api/face-restore` |
| Inpaint | 2 | `/api/inpaint` |
| Outpaint | 2 | `/api/outpaint` |
| Unblur | 2 | `/api/unblur` |
| Convert Format | 0 | `/api/convert` (FREE) |

---

## 🧪 Testing the Fixes

### Test Credit Deduction
```python
# Run the test script
python test_credit_system.py
```

### Test Individual Endpoints

#### 1. Test Remove Background (NEW)
```bash
curl -X POST http://localhost:5000/api/remove-bg \
  -F "image=@test_image.png" \
  -H "Cookie: session=your_session_cookie"
```

Expected Response:
```json
{
  "success": true,
  "output_url": "/static/images/...",
  "credits_used": 1,
  "remaining_credits": 99
}
```

#### 2. Test Any Tool Endpoint
All endpoints follow the same pattern:
- Checks credits BEFORE operation
- Deducts from session AND database
- Returns remaining credits
- Proper error if insufficient

#### 3. Verify Database Sync
```python
from models import User
from app import db

user = User.query.filter_by(id='user_id').first()
print(f"Database credits: {user.credits}")
print(f"Total used: {user.total_used}")
```

---

## 🔍 What Changed in the Code

### Before (Problems):
```python
# ❌ Inconsistent credit check
if user_data.get('credits', 0) < credits_needed:
    return error

# ❌ Direct session deduction (no DB sync)
session['user_data']['credits'] -= credits_needed

# ❌ Different costs in different files
```

### After (Fixed):
```python
# ✅ Unified credit system
success, remaining_credits, error_msg = check_and_deduct_credits(
    user_data, credits_needed
)

# ✅ This function:
# - Checks sufficient credits
# - Deducts from session
# - Updates User.credits in database
# - Commits transaction
# - Returns remaining balance
```

---

## 📝 API Response Format

All tool endpoints now return:
```json
{
  "success": true,
  "output_url": "/static/images/abc123.png",
  "image_url": "/static/images/abc123.png",
  "filename": "abc123.png",
  "image_id": "abc123",
  "credits_used": 2,
  "remaining_credits": 98,
  "meta": {
    "orig_w": 1024,
    "orig_h": 1024,
    "duration_ms": 1500
  }
}
```

Error Response (Insufficient Credits):
```json
{
  "error": "Insufficient credits. Need 2 KU, have 1."
}
```
Status Code: `402 Payment Required`

---

## 🐛 Debugging

### Check if credits are deducting properly:
```python
# Before operation
print(f"Before: {session['user_data']['credits']}")

# After operation
print(f"After: {session['user_data']['credits']}")

# Check database
user = User.query.filter_by(id=user_id).first()
print(f"DB: {user.credits}")
```

### Common Issues:

1. **Credits not deducting**: 
   - Check session is active
   - Verify user_id in session
   - Ensure database connection

2. **Double deduction**: 
   - ✅ FIXED - All endpoints now use single deduction

3. **Wrong credit costs**: 
   - ✅ FIXED - All costs standardized across files

---

## 📚 Documentation Files

- `FIXES_APPLIED.md` - Complete list of all fixes
- `test_credit_system.py` - Test script for credit system
- `credit_utils.py` - Credit cost definitions
- `credit_system.py` - Core credit management
- `app.py` - All API endpoints

---

## ✅ Success Indicators

If everything is working correctly:

1. ✅ No syntax errors when importing
2. ✅ Credit costs are consistent (see test output)
3. ✅ All 9 endpoints exist and respond
4. ✅ Credits deduct once (not twice)
5. ✅ Database and session stay in sync
6. ✅ Proper error messages for insufficient credits

---

## 🎯 Next Steps

1. Start the application: `python main.py`
2. Test each endpoint with real requests
3. Monitor credit deductions in database
4. Verify user experience in frontend
5. Check logs for any errors

---

**Status**: ✅ Ready to run
**Last Updated**: December 24, 2025
**Version**: Fixed and Standardized

---

## 🧪 User Testing Mode

To let testers use the app without external auth:

1) Start the app
```powershell
python main.py
```

2) Create a demo user session
```powershell
curl -X POST http://localhost:5000/api/test/demo-login \
  -H "Content-Type: application/json" \
  -d '{"email":"tester@example.com","username":"Tester","credits":200}'
```

3) Healthcheck
```powershell
curl http://localhost:5000/api/test/health
```

Notes
- Demo login seeds a local user in the SQLite DB and attaches session with KU credits.
- Heavy AI features (diffusers) are optional; keep testing focused on endpoints that don’t require large model downloads.
