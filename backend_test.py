import requests
import sys
import json
from datetime import datetime

class EDHALMSAPITester:
    def __init__(self, base_url="https://learningada.preview.emergentagent.com"):
        self.base_url = base_url
        self.token = None
        self.tenant_id = None
        self.course_id = None
        self.module_id = None
        self.tests_run = 0
        self.tests_passed = 0

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.base_url}/api/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        if self.token:
            test_headers['Authorization'] = f'Bearer {self.token}'
        
        if headers:
            test_headers.update(headers)

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        print(f"   Method: {method}")
        if data:
            print(f"   Data: {json.dumps(data, indent=2)}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers, timeout=30)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=test_headers, timeout=30)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers, timeout=30)

            print(f"   Response Status: {response.status_code}")
            
            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ PASSED - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2)[:500]}...")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ FAILED - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {json.dumps(error_data, indent=2)}")
                except:
                    print(f"   Error: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ FAILED - Exception: {str(e)}")
            return False, {}

    def test_signup_school(self):
        """Test school signup"""
        signup_data = {
            "school_name": "Universidad Test",
            "tenant_slug": "uni-test",
            "admin_email": "admin@unittest.com",
            "admin_password": "TestPass123!",
            "admin_first_name": "Admin",
            "admin_last_name": "Test"
        }
        
        success, response = self.run_test(
            "School Signup",
            "POST",
            "auth/signup-school",
            200,
            data=signup_data
        )
        
        if success and 'tokens' in response:
            self.token = response['tokens']['access_token']
            if 'tenant' in response:
                self.tenant_id = response['tenant']['id']
            print(f"   ✅ Token obtained: {self.token[:20]}...")
            print(f"   ✅ Tenant ID: {self.tenant_id}")
            return True
        return False

    def test_login(self):
        """Test login with created credentials"""
        login_data = {
            "email": "admin@unittest.com",
            "password": "TestPass123!"
        }
        
        success, response = self.run_test(
            "Login",
            "POST",
            "auth/login",
            200,
            data=login_data
        )
        
        if success and 'access_token' in response:
            self.token = response['access_token']
            print(f"   ✅ Login token: {self.token[:20]}...")
            return True
        return False

    def test_get_current_user(self):
        """Test get current user"""
        success, response = self.run_test(
            "Get Current User",
            "GET",
            "auth/me",
            200
        )
        
        if success and 'email' in response:
            print(f"   ✅ User email: {response['email']}")
            return True
        return False

    def test_create_course(self):
        """Test course creation"""
        course_data = {
            "title": "Introducción a Python",
            "description": "Curso básico de programación en Python",
            "thumbnail_url": None
        }
        
        success, response = self.run_test(
            "Create Course",
            "POST",
            "courses",
            200,
            data=course_data
        )
        
        if success and 'id' in response:
            self.course_id = response['id']
            print(f"   ✅ Course ID: {self.course_id}")
            return True
        return False

    def test_list_courses(self):
        """Test listing courses"""
        success, response = self.run_test(
            "List Courses",
            "GET",
            "courses",
            200
        )
        
        if success and isinstance(response, list):
            print(f"   ✅ Found {len(response)} courses")
            return True
        return False

    def test_get_course(self):
        """Test getting specific course"""
        if not self.course_id:
            print("❌ No course ID available for testing")
            return False
            
        success, response = self.run_test(
            "Get Course",
            "GET",
            f"courses/{self.course_id}",
            200
        )
        
        if success and 'title' in response:
            print(f"   ✅ Course title: {response['title']}")
            return True
        return False

    def test_update_course(self):
        """Test updating course to published"""
        if not self.course_id:
            print("❌ No course ID available for testing")
            return False
            
        update_data = {
            "is_published": True
        }
        
        success, response = self.run_test(
            "Update Course (Publish)",
            "PUT",
            f"courses/{self.course_id}",
            200,
            data=update_data
        )
        
        if success and response.get('is_published') == True:
            print(f"   ✅ Course published successfully")
            return True
        return False

    def test_create_module(self):
        """Test module creation"""
        if not self.course_id:
            print("❌ No course ID available for testing")
            return False
            
        module_data = {
            "title": "Módulo 1: Fundamentos",
            "description": "Introducción a los conceptos básicos",
            "order": 1
        }
        
        success, response = self.run_test(
            "Create Module",
            "POST",
            f"courses/{self.course_id}/modules",
            200,
            data=module_data
        )
        
        if success and 'id' in response:
            self.module_id = response['id']
            print(f"   ✅ Module ID: {self.module_id}")
            return True
        return False

    def test_create_lesson(self):
        """Test lesson creation"""
        if not self.module_id:
            print("❌ No module ID available for testing")
            return False
            
        lesson_data = {
            "title": "Lección 1: Variables",
            "lesson_type": "text",
            "content": "En esta lección aprenderemos sobre variables en Python...",
            "video_url": None,
            "file_url": None,
            "order": 1
        }
        
        success, response = self.run_test(
            "Create Lesson",
            "POST",
            f"modules/{self.module_id}/lessons",
            200,
            data=lesson_data
        )
        
        if success and 'id' in response:
            print(f"   ✅ Lesson ID: {response['id']}")
            return True
        return False

    def test_get_subscription(self):
        """Test getting subscription"""
        success, response = self.run_test(
            "Get My Subscription",
            "GET",
            "subscriptions/my-subscription",
            200
        )
        
        if success and 'status' in response:
            print(f"   ✅ Subscription status: {response['status']}")
            print(f"   ✅ Subscription plan: {response.get('plan', 'N/A')}")
            return True
        return False

def main():
    print("🚀 Starting EDHA LMS API Tests")
    print("=" * 50)
    
    tester = EDHALMSAPITester()
    
    # Test sequence
    test_results = []
    
    # Authentication Tests
    print("\n📋 AUTHENTICATION TESTS")
    print("-" * 30)
    test_results.append(("School Signup", tester.test_signup_school()))
    test_results.append(("Login", tester.test_login()))
    test_results.append(("Get Current User", tester.test_get_current_user()))
    
    # Course Tests
    print("\n📚 COURSE TESTS")
    print("-" * 30)
    test_results.append(("Create Course", tester.test_create_course()))
    test_results.append(("List Courses", tester.test_list_courses()))
    test_results.append(("Get Course", tester.test_get_course()))
    test_results.append(("Update Course", tester.test_update_course()))
    
    # Module and Lesson Tests
    print("\n📖 MODULE & LESSON TESTS")
    print("-" * 30)
    test_results.append(("Create Module", tester.test_create_module()))
    test_results.append(("Create Lesson", tester.test_create_lesson()))
    
    # Subscription Tests
    print("\n💳 SUBSCRIPTION TESTS")
    print("-" * 30)
    test_results.append(("Get Subscription", tester.test_get_subscription()))
    
    # Print final results
    print("\n" + "=" * 50)
    print("📊 FINAL TEST RESULTS")
    print("=" * 50)
    
    passed_tests = []
    failed_tests = []
    
    for test_name, result in test_results:
        if result:
            passed_tests.append(test_name)
            print(f"✅ {test_name}")
        else:
            failed_tests.append(test_name)
            print(f"❌ {test_name}")
    
    print(f"\n📈 Summary: {len(passed_tests)}/{len(test_results)} tests passed")
    
    if failed_tests:
        print(f"\n❌ Failed Tests:")
        for test in failed_tests:
            print(f"   - {test}")
        return 1
    else:
        print(f"\n🎉 All tests passed!")
        return 0

if __name__ == "__main__":
    sys.exit(main())