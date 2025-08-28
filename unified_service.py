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
        self.base_url = "https://e1e07499-d292-4451-b55b-9647412a4052-00-3cl7v3i6gfvjy.spock.replit.dev/api"
        self.app_name = "imagegene"
        self.penora_api_key = os.getenv("PENORA_API_KEY", "")
        logger.info("UnifiedService initialized with Penora API integration")
    
    def get_user_info(self, user_id: str) -> Dict[str, Any]:
        """Get user information from Penora API"""
        try:
            headers = {
                'X-API-Key': self.penora_api_key,
                'Content-Type': 'application/json',
                'X-App-Source': self.app_name
            }
            
            response = requests.get(
                f"{self.base_url}/user/{user_id}/info",
                headers=headers,
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success', True):
                    logger.info(f"Retrieved Penora user info for {user_id}")
                    return {
                        'success': True,
                        'credits': data.get('credits', data.get('ku_balance', 0)),
                        'storage': data.get('storage', {'used_mb': 0, 'limit_mb': 1.0}),
                        'user_info': data.get('user_info', {})
                    }
            
            logger.warning(f"Failed to get Penora user info: {response.status_code}")
            return {'success': False, 'error': 'Failed to retrieve user info from Penora'}
            
        except Exception as e:
            logger.error(f"Error getting Penora user info: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_user_credits(self, user_id: str) -> int:
        """Get user's current credit balance - REDIRECTED TO JWT SYSTEM"""
        try:
            # ALWAYS use JWT system instead of API calls
            from jwt_credit_service import jwt_credit_service
            jwt_credits = jwt_credit_service.extract_credits_from_jwt()
            
            if jwt_credits is not None:
                logger.info(f"🎫 JWT REDIRECT: Using JWT credits ({jwt_credits} KU) for user {user_id}")
                return jwt_credits
            else:
                logger.warning(f"⚠️ NO JWT TOKEN: No credits available for user {user_id}")
                return 0
                
        except Exception as e:
            logger.error(f"Error getting JWT credits: {e}")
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
        """Deduct KU coins from Penora API"""
        try:
            headers = {
                'Authorization': f'Bearer {self.penora_api_key}',
                'Content-Type': 'application/json',
                'X-App-Source': self.app_name
            }
            
            response = requests.post(
                f"{self.base_url}/deduct-credits",
                json={
                    'user_id': user_id,
                    'amount': amount,
                    'app_source': self.app_name,
                    'description': description,
                    'project_code': project_code or 'default'
                },
                headers=headers,
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    logger.info(f"Deducted {amount} credits from {user_id} via Penora for: {description}")
                    return data
            
            logger.warning(f"Failed to deduct credits via Penora: {response.status_code}")
            return {'success': False, 'error': 'Failed to deduct credits from Penora'}
            
        except Exception as e:
            logger.error(f"Error deducting credits via Penora: {e}")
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
                timeout=10  # Shorter timeout for file uploads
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
                params['app'] = app_filter
            params = params if params else {'user_id': user_id}
            
            response = requests.get(
                f"{self.base_url}/api/unified/projects",
                params=params,
                timeout=3
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    logger.info(f"Retrieved {data['total_count']} projects for {user_id}")
                    return data.get('all_projects', [])
            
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
                f"{self.base_url}/api/unified/storage-stats",
                params={'user_id': user_id},
                timeout=3
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    return data['storage_stats']
            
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