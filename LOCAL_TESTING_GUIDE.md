# ImageGene - Local User Testing Guide

## ✅ Setup Complete for Local Testing

All Replit domain references have been removed. The application is now configured for **local user testing** before deployment to sukusuku.ai.

---

## 🚀 Starting the Application

### 1. Start the Server
```powershell
# Terminal 1 - Start Flask server
.venv\Scripts\activate
python main.py
```

Server will run on: **http://localhost:5000**

### 2. Access the Application
Open your browser and go to: **http://localhost:5000**

---

## 👤 User Testing Flow

### Testing as a New User:

1. **Go to**: http://localhost:5000/test_auth
2. **Fill in test user form**:
   - Username: Test User
   - Email: test@example.com
   - Credits: 100 (starting balance)
3. **Click**: Continue to ImageGene
4. **Dashboard loads** with 100 KU credits

### Available Tools to Test:

| Tool | Cost | Action |
|------|------|--------|
| Generate (Text→Image) | 3 KU | Create images from text prompts |
| Image-to-Image | 2 KU | Transform existing images |
| Remove Background | 1 KU | Remove image backgrounds |
| Upscale | 2 KU | Enhance image resolution |
| Face Restore | 1 KU | Improve face quality |
| Inpaint | 2 KU | Fill in masked areas |
| Outpaint | 2 KU | Expand canvas |
| Unblur | 2 KU | Deblur images |
| Convert Format | FREE | Convert PNG/JPG/WEBP |

---

## 🧪 Testing Checklist

### Credit System:
- [ ] User starts with correct credit balance
- [ ] Credits deduct after each operation
- [ ] No duplicate deductions
- [ ] Dashboard shows correct remaining balance
- [ ] Database syncs with session credits

### User Interface:
- [ ] Navigation works smoothly
- [ ] File uploads work
- [ ] Image previews display correctly
- [ ] Error messages are clear
- [ ] Response times are acceptable

### API Endpoints:
- [ ] `/api/generate` - Text to image
- [ ] `/api/img2img` - Image transformation
- [ ] `/api/remove-bg` - Background removal ⭐ NEW
- [ ] `/api/upscale` - Image upscaling
- [ ] `/api/face-restore` - Face restoration
- [ ] `/api/inpaint` - Inpainting
- [ ] `/api/outpaint` - Outpainting
- [ ] `/api/unblur` - Unblurring
- [ ] `/api/convert` - Format conversion

### Error Handling:
- [ ] Proper error when insufficient credits
- [ ] Proper error for invalid inputs
- [ ] Proper error messages for service failures

---

## 📊 Local Configuration

Your `.env` file is configured for **local testing**:

```env
# API Configuration
PROVIDER_PRIMARY=deepinfra          # AI image provider
DEEPINFRA_API_KEY=lJGiWCT2d...      # Your DeepInfra token
PUBLIC_BASE_URL=http://localhost:5000  # Local URL

# Database
DATABASE_URL=sqlite:///imagegene.db  # Local SQLite database

# Session
SESSION_SECRET=imagegene-dev-secret-key-2024

# Environment
DEBUG=True                           # Debug mode ON for development
FLASK_ENV=development
```

---

## 🗄️ Database

The application uses **SQLite** for local testing:
- **Location**: `imagegene.db` (in project root)
- **Auto-created**: On first run
- **Reset**: Delete `imagegene.db` to start fresh

### Check Database:
```bash
# View user credits
sqlite3 imagegene.db "SELECT id, email, credits, total_used FROM users;"

# View credit transactions
sqlite3 imagegene.db "SELECT * FROM credit_transactions ORDER BY timestamp DESC LIMIT 10;"
```

---

## 🧑‍💻 Test Scenarios

### Scenario 1: New User Journey
1. Access `/test_auth`
2. Create new test user (100 credits)
3. Go to studio
4. Generate an image (should cost 3 KU)
5. Verify: 97 credits remaining
6. Verify: Database updated

### Scenario 2: Insufficient Credits
1. Create user with 1 credit
2. Try to generate image (needs 3)
3. Should get error: "Insufficient credits"
4. Status code: 402
5. Credits should NOT deduct

### Scenario 3: Multiple Operations
1. Start with 50 credits
2. Upscale image (2 credits) → 48 left
3. Remove background (1 credit) → 47 left
4. Face restore (1 credit) → 46 left
5. Verify all deductions in database

### Scenario 4: Database Persistence
1. Generate image with User A
2. Close browser
3. Return to `/test_auth` with same email
4. Verify credits are preserved from database
5. Verify previous images appear in history

---

## 🔧 Debugging

### Check Logs:
```bash
# Terminal should show:
# ✅ Database tables created
# ✅ Unified Service initialized
# ✅ Flask running on http://127.0.0.1:5000
# ✅ Debugger PIN for remote debugging
```

### Check Credits Manually:
```python
# In Python REPL:
from models import User
from app import db

user = User.query.filter_by(email='test@example.com').first()
print(f"Credits: {user.credits}")
print(f"Total Used: {user.total_used}")
print(f"Total Purchased: {user.total_purchased}")
```

### Common Issues:

**Issue**: "Insufficient credits" with 100 balance
- **Fix**: Clear database and restart
- `rm imagegene.db` then `python main.py`

**Issue**: Credits not deducting
- **Fix**: Check database connection
- Verify `DATABASE_URL=sqlite:///imagegene.db` in .env

**Issue**: API returns 500 errors
- **Fix**: Check Flask logs in terminal
- Verify all dependencies installed: `pip install -r pyproject.toml`

---

## 📝 Feedback Form

### For Each Test, Document:

**Test Date**: _______________

**Test User Email**: _______________

**Operations Tested**: (circle all tested)
- Generate
- Img2Img
- Remove-BG
- Upscale
- Face Restore
- Inpaint
- Outpaint
- Unblur
- Convert

**Credit Balance Test**:
- Initial: _____ KU
- After operations: _____ KU
- Expected: _____ KU
- ✅ Matches? Yes / No

**Issues Found**:
```
(Describe any bugs or problems)




```

**Performance**: Good / Acceptable / Slow

**UI/UX Feedback**:
```
(Any suggestions for improvement)




```

---

## ✅ Ready for Deployment to sukusuku.ai

Once user testing is complete and validated:

1. **Update .env for production**:
   ```env
   PUBLIC_BASE_URL=https://imagegene.sukusuku.ai
   DATABASE_URL=postgresql://user:pass@db.sukusuku.ai/imagegene
   FLASK_ENV=production
   DEBUG=False
   ```

2. **Deploy to sukusuku.ai** with production database

3. **Run migration** to transfer test data if needed

---

## 🎯 Key Points

- ✅ All Replit domains removed
- ✅ SQLite database for easy local testing
- ✅ Test user authentication at `/test_auth`
- ✅ Credit system fully functional
- ✅ Ready for user feedback collection
- ✅ Easy to reset for fresh tests

---

**Status**: ✅ Ready for Local User Testing
**Database**: SQLite (local)
**API Calls**: DeepInfra (configured)
**Deployment**: Pending sukusuku.ai integration

Good luck with user testing! 🚀
