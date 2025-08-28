#!/usr/bin/env python3
"""
Unified Service for ImageGene Integration with Penora
Handles shared credits, workspace, and projects across both applications
"""

import requests
import logging
from typing import Dict, List, Optional, Any
import json
import base64
import os

logger = logging.getLogger(__name__)

class UnifiedService:
    """Service for unified credit and workspace management with Penora"""
    
    def __init__(self):
        self.base_url = "https://e1e07499-d292-4451-b55b-9647412a4052-00-3cl7v3i6gfvjy.spock.replit.dev"
        self.app_name = "imagegene"
        self.penora_api_key = os.getenv("PENORA_API_KEY", "Pl2UbWIUMgFNQ-iUtQZSozcSUTd1cyNtsNDMhw87bTRST2fN15qT8DP0MG8ZihhZLDcX14xZlikbuwqlIQZ-og")
        self.headers = {
            'X-API-Key': self.penora_api_key,
            'Content-Type': 'application/json'
        }
        logger.info("UnifiedService initialized with Penora unified API integration")
    
    def get_user_info(self, user_id: str) -> Dict[str, Any]:
        """Get user information from Penora unified API"""
        try:
            response = requests.get(
                f"{self.base_url}/api/unified/user-info?user_id={user_id}",
                headers=self.headers,
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success', True):
                    logger.info(f"✅ Retrieved unified user info for {user_id}: {data.get('credits', 0)} credits")
                    return {
                        'success': True,
                        'credits': data.get('credits', 0),
                        'storage': data.get('storage', {'used_mb': 0, 'limit_mb': 1.0, 'available_mb': 1.0}),
                        'user_info': data.get('user_info', {})
                    }
            
            logger.warning(f"❌ Failed to get unified user info: {response.status_code}")
            return {'success': False, 'error': f'API returned {response.status_code}'}
            
        except Exception as e:
            logger.error(f"❌ Error getting unified user info: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_user_credits(self, user_id: str) -> int:
        """Get user's current credit balance"""
        try:
            user_info = self.get_user_info(user_id)
            if user_info.get('success'):
                return user_info.get('credits', 0)
            return 0
        except Exception as e:
            logger.error(f"Error getting user credits: {e}")
            return 0
    
    def check_credits_available(self, user_id: str, required_credits: int) -> bool:
        """Check if user has enough credits for an operation"""
        try:
            current_credits = self.get_user_credits(user_id)
            return current_credits >= required_credits
        except Exception as e:
            logger.error(f"Error checking credits availability: {e}")
            return False
    
    def deduct_credits(self, user_id: str, amount: int, description: str, project_code: Optional[str] = None) -> Dict[str, Any]:
        """Deduct KU coins from unified Penora API"""
        try:
            response = requests.post(
                f"{self.base_url}/api/unified/deduct-credits",
                json={
                    'user_id': user_id,
                    'amount': amount,
                    'app_name': self.app_name,
                    'description': description,
                    'project_code': project_code or f'IMG_{int(os.urandom(4).hex(), 16)}'
                },
                headers=self.headers,
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    logger.info(f"✅ Deducted {amount} KU from {user_id}: {description} (New balance: {data.get('new_balance', 'unknown')})")
                    return data
            
            logger.warning(f"❌ Failed to deduct credits via unified API: {response.status_code}")
            return {'success': False, 'error': f'Failed to deduct credits: {response.status_code}'}
            
        except Exception as e:
            logger.error(f"❌ Error deducting credits via unified API: {e}")
            return {'success': False, 'error': str(e)}
    
    def save_project(self, user_id: str, project_type: str, title: str, 
                    content: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Save project to unified workspace"""
        try:
            response = requests.post(
                f"{self.base_url}/api/unified/save-project",
                json={
                    'user_id': user_id,
                    'app_source': self.app_name,
                    'project_type': project_type,
                    'title': title,
                    'content': content,
                    'metadata': metadata if metadata is not None else {}
                },
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    logger.info(f"Saved project {data['project_code']} for {user_id}: {title}")
                    return data
            
            logger.warning(f"Failed to save project: {response.status_code}")
            return {'success': False, 'error': 'Failed to save project'}
            
        except Exception as e:
            logger.error(f"Error saving project: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_all_projects(self, user_id: str, app_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get all user projects from both Penora and ImageGene"""
        try:
            params = {'user_id': user_id}
            if app_filter:
                params['app_filter'] = app_filter
            
            response = requests.get(
                f"{self.base_url}/api/unified/user-projects",
                params=params,
                headers=self.headers,
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    projects = data.get('projects', [])
                    logger.info(f"✅ Retrieved {len(projects)} projects for {user_id}")
                    return projects
            
            logger.warning(f"Failed to get projects: {response.status_code}")
            return []
            
        except Exception as e:
            logger.error(f"Error getting projects: {e}")
            return []
    
    def get_projects_for_dropdown(self, user_id: str) -> List[Dict[str, Any]]:
        """Get formatted projects for dropdown selection"""
        try:
            projects = self.get_all_projects(user_id)
            dropdown_options = []
            
            for project in projects:
                dropdown_options.append({
                    "value": project['code'],
                    "label": f"[{project['app_source'].upper()}] {project['title']}",
                    "type": project['project_type'],
                    "app": project['app_source'],
                    "size": f"{project.get('size_mb', 0):.2f}MB"
                })
            
            # Sort by app source (Penora first, then ImageGene)
            dropdown_options.sort(key=lambda x: (x['app'], x['label']))
            
            return dropdown_options
            
        except Exception as e:
            logger.error(f"Error formatting projects for dropdown: {e}")
            return []
    
    def get_storage_stats(self, user_id: str) -> Dict[str, Any]:
        """Get storage statistics across both apps"""
        try:
            response = requests.get(
                f"{self.base_url}/api/unified/user-info?user_id={user_id}",
                headers=self.headers,
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success') and 'storage' in data:
                    return data['storage']
            
            return {
                "used_mb": 0,
                "limit_mb": 1.0,
                "available_mb": 1.0,
                "usage_percentage": 0.0
            }
            
        except Exception as e:
            logger.error(f"Error getting storage stats: {e}")
            return {
                "used_mb": 0,
                "limit_mb": 1.0,
                "available_mb": 1.0,
                "usage_percentage": 0.0
            }
    
    def get_transaction_history(self, user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get user's credit transaction history"""
        try:
            response = requests.get(
                f"{self.base_url}/api/unified/transactions",
                params={'user_id': user_id, 'limit': limit},
                timeout=3
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    return data.get('all_transactions', [])
            
            return []
            
        except Exception as e:
            logger.error(f"Error getting transaction history: {e}")
            return []
    
    def create_or_update_user(self, user_id: str, username: str, email: str) -> Dict[str, Any]:
        """Create or update user in unified system"""
        try:
            response = requests.post(
                f"{self.base_url}/api/unified/create-user",
                json={
                    'user_id': user_id,
                    'username': username,
                    'email': email,
                    'initial_credits': 50
                },
                timeout=3
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    logger.info(f"Created/updated user {user_id} in unified system")
                    return data
            
            return {'success': False, 'error': 'Failed to create/update user'}
            
        except Exception as e:
            logger.error(f"Error creating/updating user: {e}")
            return {'success': False, 'error': str(e)}

# Global instance
unified_service = UnifiedService()

def get_unified_service() -> UnifiedService:
    """Get the global unified service instance"""
    return unified_service