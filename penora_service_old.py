"""
Penora Integration Service
Handles real Penora project fetching and KU coins integration
"""

import logging
import requests
import os
from datetime import datetime

class PenoraService:
    def __init__(self):
        self.sukusuku_api_base = "https://sukusuku.ai/api"
        self.penora_api_base = "https://sukusuku.ai/apps/penora/api"
        
    def get_real_penora_projects(self, user_token=None, user_id=None):
        """Fetch real Penora projects for the authenticated user"""
        try:
            if not user_token and not user_id:
                logging.warning("No user authentication provided for Penora projects")
                return self._get_fallback_projects()
            
            # Try to fetch from Penora API with user authentication
            headers = {}
            if user_token:
                headers['Authorization'] = f'Bearer {user_token}'
            
            # First try the Penora-specific API endpoint
            try:
                penora_url = f"{self.penora_api_base}/user/projects"
                if user_id:
                    penora_url += f"?user_id={user_id}"
                
                response = requests.get(penora_url, headers=headers, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('success') and data.get('projects'):
                        projects = data['projects']
                        logging.info(f"Successfully fetched {len(projects)} real Penora projects")
                        return {'success': True, 'projects': projects}
                    
            except requests.RequestException as e:
                logging.warning(f"Penora API request failed: {e}")
            
            # Fallback to SukuSuku.ai general API
            try:
                sukusuku_url = f"{self.sukusuku_api_base}/user/workspace/projects"
                if user_id:
                    sukusuku_url += f"?user_id={user_id}"
                
                response = requests.get(sukusuku_url, headers=headers, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('projects'):
                        # Transform to expected format
                        projects = []
                        for project in data['projects']:
                            projects.append({
                                'id': project.get('id', f"PROJ_{project.get('name', 'Unknown')}"),
                                'title': project.get('title', project.get('name', 'Untitled Project')),
                                'name': project.get('name', 'Untitled Project'),
                                'referral_code': project.get('referral_code', project.get('id')),
                                'status': project.get('status', 'active'),
                                'created_at': project.get('created_at'),
                                'description': project.get('description', '')
                            })
                        
                        logging.info(f"Successfully fetched {len(projects)} projects from SukuSuku.ai API")
                        return {'success': True, 'projects': projects}
                        
            except requests.RequestException as e:
                logging.warning(f"SukuSuku.ai API request failed: {e}")
            
            # If all API calls fail, return fallback projects
            logging.warning("All Penora API calls failed, using fallback projects")
            return self._get_fallback_projects()
            
        except Exception as e:
            logging.error(f"Error fetching Penora projects: {e}")
            return self._get_fallback_projects()
    
    def _get_fallback_projects(self):
        """Return demo projects when real projects cannot be fetched"""
        fallback_projects = [
            {
                "id": "DEMO001",
                "title": "The Enchanted Forest Chronicles",
                "name": "The Enchanted Forest Chronicles",
                "referral_code": "DEMO001",
                "status": "demo",
                "description": "A fantasy adventure through magical woods"
            },
            {
                "id": "DEMO002", 
                "title": "Mystery of the Lost Kingdom",
                "name": "Mystery of the Lost Kingdom",
                "referral_code": "DEMO002",
                "status": "demo",
                "description": "Uncover secrets of an ancient civilization"
            },
            {
                "id": "DEMO003",
                "title": "Space Adventure: Beyond the Stars",
                "name": "Space Adventure: Beyond the Stars", 
                "referral_code": "DEMO003",
                "status": "demo",
                "description": "Epic journey through distant galaxies"
            },
            {
                "id": "DEMO004",
                "title": "Dragon's Quest: The Ancient Prophecy",
                "name": "Dragon's Quest: The Ancient Prophecy",
                "referral_code": "DEMO004",
                "status": "demo",
                "description": "Fulfill your destiny with dragons and magic"
            },
            {
                "id": "DEMO005",
                "title": "Cyberpunk Future: Neon Dreams",
                "name": "Cyberpunk Future: Neon Dreams",
                "referral_code": "DEMO005",
                "status": "demo",
                "description": "Navigate a high-tech dystopian society"
            }
        ]
        
        logging.info(f"Using {len(fallback_projects)} demo projects as fallback")
        return {'success': True, 'projects': fallback_projects}
    
    def sync_ku_coins_with_penora(self, user_id, user_token=None):
        """Synchronize KU coins balance with Penora system"""
        try:
            if not user_token:
                logging.warning("No user token provided for KU coins sync")
                return {'success': False, 'error': 'No authentication token'}
            
            headers = {'Authorization': f'Bearer {user_token}'}
            
            # Fetch KU coins balance from Penora
            balance_url = f"{self.penora_api_base}/user/ku-coins/balance"
            response = requests.get(balance_url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                ku_coins_balance = data.get('ku_coins', 0)
                
                # Update local user balance
                from app import db
                from models import User
                
                user = User.query.filter_by(id=user_id).first()
                if user:
                    user.credits = ku_coins_balance
                    db.session.commit()
                    
                    logging.info(f"Synced KU coins balance: {ku_coins_balance} for user {user_id}")
                    return {'success': True, 'ku_coins': ku_coins_balance}
                    
        except Exception as e:
            logging.error(f"Error syncing KU coins with Penora: {e}")
            
        return {'success': False, 'error': 'Failed to sync KU coins'}
    
    def get_required_credentials(self):
        """Return information about required credentials to access real Penora data"""
        return {
            'credentials_needed': [
                'PENORA_API_KEY or user authentication token',
                'SUKUSUKU_API_KEY for SukuSuku.ai integration',
                'User session token from SukuSuku.ai authentication'
            ],
            'endpoints_needed': [
                'https://sukusuku.ai/api/user/workspace/projects',
                'https://sukusuku.ai/apps/penora/api/user/projects',
                'https://sukusuku.ai/apps/penora/api/user/ku-coins/balance'
            ],
            'authentication_methods': [
                'Bearer token authentication',
                'User ID and session-based authentication',
                'SukuSuku.ai OAuth integration'
            ]
        }

# Global instance
penora_service = PenoraService()