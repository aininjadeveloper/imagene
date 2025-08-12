# ImageGene - Professional AI Image Generator

<div align="center">

![ImageGene](https://img.shields.io/badge/ImageGene-AI%20Generator-red?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.11+-blue?style=for-the-badge)
![Flask](https://img.shields.io/badge/Flask-2.3+-green?style=for-the-badge)
![Stable Diffusion](https://img.shields.io/badge/SD-3.5%20Medium-purple?style=for-the-badge)

**Create stunning AI-generated images from text descriptions**

[🚀 Live Demo](#) | [📖 Documentation](#features) | [💡 Examples](#examples)

</div>

---

## ✨ Features

### 🎨 **Advanced Image Generation**
- **Latest AI Model**: Powered by Stable Diffusion 3.5 Medium for superior quality
- **Multiple Formats**: Optimized for posters, YouTube thumbnails, and concept art
- **Smart Prompting**: Advanced prompt engineering with negative prompts and style controls
- **High Quality**: Generate images up to 1440×810 resolution

### 🖥️ **Professional Interface**
- **Modern Design**: Clean, responsive interface inspired by professional design tools
- **Dark/Light Themes**: Adaptive theming for comfortable use
- **Interactive Examples**: One-click prompt examples to get started quickly
- **Real-time Feedback**: Live character counting and generation progress

### 📊 **User Experience**
- **Smart History**: Automatic saving of your last 10 generations with replay functionality
- **Statistics Tracking**: Monitor your creative output and credit usage
- **Helpful Guidance**: Built-in tips and comprehensive help system
- **Mobile Friendly**: Fully responsive design that works on all devices

### ⚡ **Performance & Reliability**
- **Fast Generation**: Typical generation time of 5-15 seconds
- **Error Handling**: Robust error handling with informative messages
- **Session Management**: Secure session handling with credit tracking
- **Auto-saving**: Never lose your creations with automatic local storage

## 🚀 Quick Start

### Prerequisites

- Python 3.11 or higher
- DeepInfra API account ([Sign up free](https://deepinfra.com/))

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd imagegene
   ```

2. **Install dependencies**
   ```bash
   pip install flask requests python-dotenv
   # Or use requirements if available:
   # pip install -r requirements.txt
   ```

3. **Configure environment**
   ```bash
   cp .env.template .env
   ```
   
   Edit `.env` with your credentials:
   ```env
   DEEPINFRA_TOKEN=your_actual_deepinfra_token_here
   SESSION_SECRET=your-secure-random-session-secret
   ```

4. **Start the application**
   ```bash
   python app.py
   ```

5. **Open in browser**
   
   Navigate to `http://localhost:5000` and start creating!

## 🎯 Usage Examples {#examples}

### Basic Image Generation
```text
"Epic cyberpunk city-scape movie poster with neon dragon flying over skyscrapers"
```

### Advanced Prompting
```text
"Minimalist forest landscape with misty mountains, digital art style, soft lighting, serene mood, muted green and blue tones"
```

### Style-Specific Prompts
```text
Poster: "Movie poster style, dramatic lighting, bold typography space"
Thumbnail: "YouTube thumbnail, bright colors, clear focal point, text overlay ready"
Concept Art: "Game concept art, detailed environment, fantasy setting"
```

## 🛠️ Configuration

### Environment Variables

| Variable | Required | Description | Default |
|----------|----------|-------------|---------|
| `DEEPINFRA_TOKEN` | ✅ | Your DeepInfra API token | - |
| `SESSION_SECRET` | ✅ | Flask session secret key | - |

### Supported Image Formats

| Format | Dimensions | Best For |
|--------|------------|----------|
| **Poster** | 1024×1536 (2:3) | Movie posters, book covers, wall art |
| **Thumbnail** | 1440×810 (16:9) | YouTube thumbnails, social media banners |
| **Concept Art** | 1024×1024 (1:1) | Game art, character design, icons |

## 🏗️ Project Architecture

