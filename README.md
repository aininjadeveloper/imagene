# ImageGene - AI Text-to-Image Generator

ImageGene is a modern Flask web application that generates high-quality images from text prompts using DeepInfra's Stable Diffusion XL API. It's optimized for creating posters, YouTube thumbnails, and concept art with different aspect ratios.

## Features

- **Text-to-Image Generation**: Create stunning images from descriptive text prompts
- **Multiple Aspect Ratios**: 
  - Poster (2:3 Portrait) - 1024×1536
  - YouTube Thumbnail (16:9) - 1440×810  
  - Concept Art (1:1 Square) - 1024×1024
- **Advanced Controls**: Fine-tune generation with guidance scale, steps, negative prompts, and seeds
- **Image Upscaling**: 2x upscaling using Real-ESRGAN
- **History Management**: Keep track of your last 10 generations with localStorage
- **Credit System**: Built-in credit tracking for future monetization
- **Responsive Design**: Beautiful, mobile-friendly interface using Tailwind CSS

## Quick Start

### Prerequisites

- Python 3.11+
- DeepInfra API token ([Get one here](https://deepinfra.com/))

### Installation

1. **Clone or download the project files**

2. **Install dependencies**:
   ```bash
   pip install flask requests python-dotenv
   ```

3. **Set up environment variables**:
   ```bash
   cp .env.template .env
   ```
   
   Edit `.env` and add your DeepInfra token:
   ```
   DEEPINFRA_TOKEN=your_actual_token_here
   SESSION_SECRET=your-secure-session-secret
   ```

4. **Run the application**:
   ```bash
   python app.py
   ```

5. **Open your browser** and go to `http://localhost:5000`

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `DEEPINFRA_TOKEN` | Yes | Your DeepInfra API token |
| `SESSION_SECRET` | Yes | Secret key for Flask sessions |

## Project Structure

