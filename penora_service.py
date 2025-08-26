import requests
import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

class PenoraService:
    """Service for integrating with Penora API to fetch user projects"""
    
    def __init__(self):
        # Real Penora API configuration from documentation
        self.base_url = "https://e1e07499-d292-4451-b55b-9647412a4052-00-3cl7v3i6gfvjy.spock.replit.dev"
        self.api_endpoints = {
            'user_projects': '/api/user-projects',
            'project_detail': '/api/project/{project_code}',
            'cross_app_auth': '/api/cross-app/auth'
        }
        
    def get_user_projects(self, user_id: str, user_info: Optional[Dict] = None) -> Dict:
        """
        Fetch user projects from real Penora API
        
        Args:
            user_id: User's unique identifier
            user_info: Optional user information dict with first_name, last_name, email
            
        Returns:
            Dict with success status and projects list
        """
        try:
            url = f"{self.base_url}{self.api_endpoints['user_projects']}"
            params = {
                'user_id': user_id
            }
            
            # Add optional user info parameters
            if user_info:
                if 'first_name' in user_info:
                    params['first_name'] = user_info['first_name']
                if 'last_name' in user_info:
                    params['last_name'] = user_info['last_name']
                if 'email' in user_info:
                    params['email'] = user_info['email']
                if 'jwt_token' in user_info:
                    params['jwt_token'] = user_info['jwt_token']
            
            logger.debug(f"Fetching projects from Penora API: {url} with user_id: {user_id}")
            
            response = requests.get(url, params=params, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                
                if data.get('success') and 'projects' in data:
                    projects = data['projects']
                    logger.info(f"Successfully loaded {len(projects)} real projects from Penora")
                    
                    # Transform projects to match expected format
                    formatted_projects = []
                    for project in projects:
                        formatted_projects.append({
                            'id': project.get('id'),
                            'title': project.get('title', 'Untitled Project'),
                            'content': project.get('content', ''),
                            'type': project.get('type', 'penora_project'),
                            'created_at': project.get('created_at'),
                            'updated_at': project.get('updated_at'),
                            'word_count': project.get('word_count', 0),
                            'size': project.get('size', 0)
                        })
                    
                    return {
                        'success': True,
                        'projects': formatted_projects,
                        'source': 'penora_api',
                        'count': len(formatted_projects),
                        'total_count': data.get('total_count', len(formatted_projects)),
                        'user_info': data.get('user_info', {})
                    }
                else:
                    logger.warning(f"Penora API returned unsuccessful response: {data}")
            else:
                logger.warning(f"Penora API returned status {response.status_code}: {response.text}")
                
        except requests.exceptions.RequestException as e:
            logger.warning(f"Failed to connect to Penora API: {e}")
        except Exception as e:
            logger.error(f"Unexpected error fetching from Penora API: {e}")
        
        # Fallback to demo projects if API fails
        logger.warning("Penora API unavailable, using fallback demo projects")
        demo_projects = self._get_demo_projects()
        
        return {
            'success': True,
            'projects': demo_projects,
            'source': 'demo_fallback',
            'count': len(demo_projects)
        }
    
    def get_project_by_code(self, project_code: str, user_id: str, user_info: Optional[Dict] = None) -> Dict:
        """
        Get specific project details by project code
        
        Args:
            project_code: Project code (e.g., "6HDC8U")
            user_id: User's unique identifier
            user_info: Optional user information
            
        Returns:
            Dict with project details
        """
        try:
            url = f"{self.base_url}{self.api_endpoints['project_detail'].format(project_code=project_code)}"
            params = {
                'user_id': user_id
            }
            
            if user_info and 'jwt_token' in user_info:
                params['jwt_token'] = user_info['jwt_token']
            
            logger.debug(f"Fetching project {project_code} from Penora API")
            
            response = requests.get(url, params=params, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                
                if data.get('success') and 'project' in data:
                    project = data['project']
                    logger.info(f"Successfully loaded project {project_code} from Penora")
                    
                    return {
                        'success': True,
                        'project': {
                            'id': project.get('id'),
                            'title': project.get('title', 'Untitled Project'),
                            'content': project.get('content', ''),
                            'type': project.get('type', 'penora_project'),
                            'created_at': project.get('created_at'),
                            'updated_at': project.get('updated_at'),
                            'word_count': project.get('word_count', 0),
                            'size': project.get('size', 0),
                            'user_id': project.get('user_id')
                        }
                    }
                else:
                    logger.warning(f"Project {project_code} not found or access denied")
            else:
                logger.warning(f"Failed to fetch project {project_code}: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Error fetching project {project_code}: {e}")
        
        return {
            'success': False,
            'error': f'Project {project_code} not found or unavailable'
        }
    
    def cross_app_auth(self, user_data: Dict) -> Dict:
        """
        Authenticate user through cross-app endpoint
        
        Args:
            user_data: Dict with jwt_token, user_id, first_name, last_name, email
            
        Returns:
            Dict with authentication result
        """
        try:
            url = f"{self.base_url}{self.api_endpoints['cross_app_auth']}"
            
            response = requests.post(url, json=user_data, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    logger.info(f"Cross-app authentication successful for user {user_data.get('user_id')}")
                    return data
                    
            logger.warning(f"Cross-app authentication failed: {response.text}")
            
        except Exception as e:
            logger.error(f"Cross-app authentication error: {e}")
        
        return {
            'success': False,
            'error': 'Authentication failed'
        }
    
    def _get_demo_projects(self) -> List[Dict]:
        """Return demo projects when API is unavailable"""
        return [
            {
                'id': 'demo_001',
                'title': 'Fantasy Novel - The Crystal Kingdom',
                'content': 'A magical realm where crystals hold ancient powers and heroes must unite to save their world from eternal darkness...',
                'type': 'novel',
                'created_at': '2024-01-15T10:30:00Z',
                'updated_at': '2024-01-15T10:30:00Z',
                'word_count': 45000,
                'size': 180000
            },
            {
                'id': 'demo_002', 
                'title': 'Sci-Fi Screenplay - Mars Colony',
                'content': 'The year is 2087. Humanity has established the first permanent colony on Mars, but mysterious signals from deep space threaten everything...',
                'type': 'screenplay',
                'created_at': '2024-02-20T14:15:00Z',
                'updated_at': '2024-02-20T14:15:00Z',
                'word_count': 12000,
                'size': 48000
            },
            {
                'id': 'demo_003',
                'title': 'Mystery Short Story - The Missing Manuscript',
                'content': 'Detective Sarah Chen stared at the empty vault where the 500-year-old manuscript should have been. The only clue was a single rose petal...',
                'type': 'short_story',
                'created_at': '2024-03-05T09:45:00Z',
                'updated_at': '2024-03-05T09:45:00Z',
                'word_count': 8500,
                'size': 34000
            },
            {
                'id': 'demo_004',
                'title': 'Historical Fiction - Renaissance Artist',
                'content': 'Florence, 1503. Leonardo da Vinci puts down his brush and contemplates his latest creation, unaware that this painting will change history...',
                'type': 'historical_fiction',
                'created_at': '2024-03-12T16:20:00Z',
                'updated_at': '2024-03-12T16:20:00Z',
                'word_count': 32000,
                'size': 128000
            },
            {
                'id': 'demo_005',
                'title': 'Poetry Collection - Urban Echoes',
                'content': 'Concrete jungle symphony,\nStreet lights paint the midnight sky,\nVoices whisper stories untold...',
                'type': 'poetry',
                'created_at': '2024-03-18T11:30:00Z',
                'updated_at': '2024-03-18T11:30:00Z',
                'word_count': 2800,
                'size': 11200
            }
        ]
    
    def get_project_by_id(self, project_id: str, user_id: str, user_info: Optional[Dict] = None) -> Dict:
        """
        Get specific project details by ID (legacy method for backward compatibility)
        
        Args:
            project_id: Project identifier
            user_id: User's unique identifier
            user_info: Optional user information
            
        Returns:
            Dict with project details
        """
        # First try to get by project code (new API)
        result = self.get_project_by_code(project_id, user_id, user_info)
        if result['success']:
            return result
            
        # Fallback: search through all projects
        projects_response = self.get_user_projects(user_id, user_info)
        
        if projects_response['success']:
            for project in projects_response['projects']:
                if project['id'] == project_id:
                    return {
                        'success': True,
                        'project': project
                    }
        
        return {
            'success': False,
            'error': 'Project not found'
        }

# Global instance
penora_service = PenoraService()