import openpyxl
from openpyxl.styles import PatternFill
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

class ExcelMemberCompleteProcessor:
    """Complete workflow: Verify NID -> Fill Smart ID & National ID"""
    
    def __init__(self, excel_file_path, headless=False):
        """Initialize with Excel file path"""
        self.excel_file = excel_file_path
        self.workbook = openpyxl.load_workbook(excel_file_path)
        self.worksheet = self.workbook.active
        
        # Setup Selenium
        chrome_options = Options()
        if headless:
            chrome_options.add_argument("--headless")
        
        self.driver = webdriver.Chrome(
            service=Service(ChromeDriverManager().install()),
            options=chrome_options
        )
        
        self.wait = WebDriverWait(self.driver, 15)
        self.base_url = "https://mfnext.microfin360.com/pmk"
        self.members_url = "https://mfnext.microfin360.com/pmk/#/members/members/index"
        
        # Color for status
        self.success_fill = PatternFill(start_color="00B050", end_color="00B050", fill_type="solid")
        self.failed_fill = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid")
    
    def extract_member_data(self):
        """Extract member IDs and ID data from Excel
        
        Expected format:
        Row 1: Headers (Member ID, Smart ID, National ID, Status)
        Rows 2+: Data
        """
        member_data = []
        
        for row_idx, row in enumerate(self.worksheet.iter_rows(min_row=2, max_row=self.worksheet.max_row, min_col=1, max_col=3, values_only=False)):
            cell_member_id = row[0]
            cell_smart_id = row[1]
            cell_national_id = row[2]
            
            member_id = cell_member_id.value
            smart_id = cell_smart_id.value
            national_id = cell_national_id.value
            
            if member_id and str(member_id).strip():
                member_data.append({
                    "row": row_idx + 2,
                    "member_id": str(member_id).strip(),
                    "smart_id": str(smart_id).strip() if smart_id else "",
                    "national_id": str(national_id).strip() if national_id else "",
                })
        
        print(f"✓ Extracted {len(member_data)} member records from Excel")
        return member_data
    
    def login(self, username, password):
        """Login to the application"""
        try:
            print("🔐 Attempting to login...")
            self.driver.get(self.base_url)
            time.sleep(2)
            
            username_field = self.wait.until(
                EC.presence_of_element_located((By.ID, "__BVID__12"))
            )
            password_field = self.driver.find_element(By.ID, "__BVID__13")
            login_button = self.driver.find_element(By.XPATH, "//button[@type='submit' and contains(text(), 'Login')]")
            
            username_field.clear()
            username_field.send_keys(username)
            password_field.clear()
            password_field.send_keys(password)
            
            login_button.click()
            time.sleep(3)
            
            print("✓ Login successful")
        except Exception as e:
            print(f"✗ Login error: {e}")
            raise
    
    def navigate_to_members(self):
        """Navigate to Member Information page"""
        try:
            self.driver.get(self.members_url)
            time.sleep(2)
        except Exception as e:
            print(f"✗ Navigation error: {e}")
            raise
    
    def search_member(self, member_id):
        """Search for a member by ID"""
        try:
            search_input = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "input[placeholder='By Name or Code or Contact No or ID of PKSF.']"))
            )
            
            search_input.clear()
            search_input.send_keys(member_id)
            time.sleep(1)
            
            search_button = self.driver.find_element(By.ID, "custom-search-btn")
            search_button.click()
            time.sleep(2)
            
            return True
        except Exception as e:
            print(f"✗ Error searching member {member_id}: {e}")
            return False
    
    # ==================== TASK 1: VERIFY NID ====================
    
    def click_nid_status_button(self):
        """Click the NID Status button to open verification modal"""
        try:
            nid_button = self.wait.until(
                EC.element_to_be_clickable((By.ID, "nid_status"))
            )
            nid_button.click()
            time.sleep(1)
            return True
        except Exception as e:
            print(f"✗ Error clicking NID Status button: {e}")
            return False
    
    def check_nid_status(self):
        """Check current NID status from dropdown"""
        try:
            self.wait.until(
                EC.presence_of_element_located((By.ID, "cbo_nid_status"))
            )
            
            dropdown = Select(self.driver.find_element(By.ID, "cbo_nid_status"))
            current_value = dropdown.first_selected_option.text
            
            print(f"  └─ Current NID Status: {current_value}")
            return current_value
        except Exception as e:
            print(f"✗ Error checking NID status: {e}")
            return None
    
    def set_nid_verified(self):
        """Set NID status to Verified"""
        try:
            dropdown = Select(self.driver.find_element(By.ID, "cbo_nid_status"))
            dropdown.select_by_value("1")  # 1 = Verified
            time.sleep(0.5)
            print(f"  └─ Set NID Status to: Verified")
            return True
        except Exception as e:
            print(f"✗ Error setting NID status: {e}")
            return False
    
    def save_nid_verification(self):
        """Click Save button in NID verification modal"""
        try:
            save_button = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[@type='submit' and contains(@class, 'btn-success')]"))
            )
            save_button.click()
            time.sleep(2)
            print(f"  └─ Saved NID Verification")
            return True
        except Exception as e:
            print(f"✗ Error saving NID verification: {e}")
            return False
    
    def verify_nid_if_needed(self):
        """Check NID status and mark as verified if needed"""
        try:
            if not self.click_nid_status_button():
                return False
            
            time.sleep(1)
            
            status = self.check_nid_status()
            
            # If already verified, just close and return True
            if status and "Verified" in status:
                print(f"  └─ Already Verified, skipping...")
                # Close modal by clicking Cancel
                try:
                    cancel_button = self.driver.find_element(By.XPATH, "//button[@type='reset' and contains(@class, 'btn-danger')]")
                    cancel_button.click()
                    time.sleep(1)
                except:
                    pass
                return True
            
            # If not verified, change to verified
            if not self.set_nid_verified():
                return False
            
            time.sleep(0.5)
            
            if not self.save_nid_verification():
                return False
            
            time.sleep(2)
            return True
        
        except Exception as e:
            print(f"✗ Error in verify_nid_if_needed: {e}")
            return False
    
    # ==================== TASK 2: UPDATE SMART ID & NATIONAL ID ====================
    
    def click_edit_button(self):
        """Click the Edit button for the first search result row"""
        try:
            edit_buttons = self.wait.until(
                EC.presence_of_all_elements_located((By.ID, "editbtn"))
            )
            
            if not edit_buttons:
                print("✗ No edit buttons found")
                return False
            
            edit_buttons[0].click()
            time.sleep(3)
            
            print(f"  └─ Clicked Edit button")
            return True
        except Exception as e:
            print(f"✗ Error clicking Edit button: {e}")
            return False
    
    def fill_identity_information(self, smart_id, national_id):
        """Fill Smart ID and National ID fields"""
        try:
            smart_id_field = self.wait.until(
                EC.presence_of_element_located((By.NAME, "txt_smart_id"))
            )
            
            national_id_field = self.driver.find_element(By.NAME, "txt_national_id")
            
            # Clear and fill Smart ID
            smart_id_field.clear()
            smart_id_field.send_keys(smart_id)
            print(f"  └─ Filled Smart ID: {smart_id}")
            time.sleep(0.5)
            
            # Clear and fill National ID
            national_id_field.clear()
            national_id_field.send_keys(national_id)
            print(f"  └─ Filled National ID: {national_id}")
            time.sleep(0.5)
            
            return True
        except Exception as e:
            print(f"✗ Error filling identity information: {e}")
            return False
    
    def save_and_exit(self):
        """Click Save & Exit button"""
        try:
            save_button = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Save & exit')]"))
            )
            save_button.click()
            time.sleep(3)
            print(f"  └─ Clicked Save & Exit")
            return True
        except Exception as e:
            print(f"✗ Error clicking Save & Exit button: {e}")
            return False
    
    # ==================== MAIN PROCESS ====================
    
    def process_member(self, member_data):
        """Complete workflow for single member:
        1. Search member
        2. Verify NID (if not already verified)
        3. Edit member
        4. Fill Smart ID and National ID
        5. Save and Exit
        """
        try:
            member_id = member_data["member_id"]
            smart_id = member_data["smart_id"]
            national_id = member_data["national_id"]
            row = member_data["row"]
            
            print(f"\n{'='*60}")
            print(f"📋 Processing Member: {member_id} (Row {row})")
            print(f"{'='*60}")
            
            # ========== STEP 1: Search Member ==========
            print(f"\n[1/4] Searching for member...")
            if not self.search_member(member_id):
                self.update_excel_row(row, "SEARCH FAILED")
                return False
            time.sleep(1)
            
            # ========== STEP 2: Verify NID ==========
            print(f"[2/4] Checking and verifying NID status...")
            if not self.verify_nid_if_needed():
                self.update_excel_row(row, "NID VERIFY FAILED")
                return False
            time.sleep(1)
            
            # Go back to members list
            self.navigate_to_members()
            time.sleep(1)
            
            # Search again for edit step
            print(f"\n[3/4] Searching member for edit...")
            if not self.search_member(member_id):
                self.update_excel_row(row, "SECOND SEARCH FAILED")
                return False
            time.sleep(1)
            
            # ========== STEP 3: Edit Member ==========
            print(f"[4/4] Editing member information...")
            if not self.click_edit_button():
                self.update_excel_row(row, "EDIT FAILED")
                return False
            time.sleep(1)
            
            # Fill identity info
            if not self.fill_identity_information(smart_id, national_id):
                self.update_excel_row(row, "FILL FAILED")
                return False
            time.sleep(1)
            
            # ========== STEP 4: Save and Exit ==========
            if not self.save_and_exit():
                self.update_excel_row(row, "SAVE FAILED")
                return False
            
            # Update Excel: Mark as "OK"
            self.update_excel_row(row, "OK")
            
            print(f"\n✓ Successfully processed member: {member_id}")
            return True
        
        except Exception as e:
            print(f"✗ Failed to process member {member_id}: {e}")
            self.update_excel_row(member_data["row"], "ERROR")
            return False
    
    def update_excel_row(self, row_number, status, column=4):
        """Update Excel cell with status"""
        try:
            cell = self.worksheet.cell(row=row_number, column=column)
            cell.value = status
            
            if status == "OK":
                cell.fill = self.success_fill
            elif "FAILED" in status or "ERROR" in status:
                cell.fill = self.failed_fill
            
            self.workbook.save(self.excel_file)
            print(f"  └─ Updated Excel row {row_number}: {status}")
        
        except Exception as e:
            print(f"✗ Error updating Excel: {e}")
    
    def process_all_members(self, username, password):
        """Main process: Login, extract members, and process each"""
        try:
            member_data_list = self.extract_member_data()
            
            if not member_data_list:
                print("✗ No member data found in Excel!")
                return
            
            self.login(username, password)
            self.navigate_to_members()
            
            results = {"success": 0, "failed": 0}
            
            for index, member_data in enumerate(member_data_list, 1):
                print(f"\n{'#'*60}")
                print(f"# Progress: {index}/{len(member_data_list)}")
                print(f"{'#'*60}")
                
                if self.process_member(member_data):
                    results["success"] += 1
                else:
                    results["failed"] += 1
                
                # Wait between members to avoid overload
                time.sleep(2)
                
                # Go back to members list for next search
                self.navigate_to_members()
            
            # Print summary
            self.print_summary(results, member_data_list)
        
        except Exception as e:
            print(f"❌ Fatal error: {e}")
        
        finally:
            self.close()

    def print_summary(self, results, member_data_list):
        """Print processing summary"""
        total = len(member_data_list)
        print(f"\n{'='*60}")
        print("📊 BATCH PROCESSING RESULTS")
        print(f"{'='*60}")
        print(f"Total Members: {total}")
        print(f"✓ Successful: {results['success']}")
        print(f"✗ Failed: {results['failed']}")
        if total > 0:
            print(f"Success Rate: {(results['success']/total)*100:.1f}%")
        print(f"{'='*60}")
        print(f"✓ Excel file updated: {self.excel_file}")

    def close(self):
        """Close browser and save Excel"""
        self.workbook.save(self.excel_file)
        self.driver.quit()
        print("\n✓ Browser closed and Excel saved")


if __name__ == "__main__":
    import sys
    import getpass
    
    try:
        # Path to your Excel file
        excel_file = "member_list.xlsx"  # Default filename, change if needed
        
        if len(sys.argv) > 1:
            excel_file = sys.argv[1]
        
        print("PMK Member Data Updater")
        print("=======================")
        print(f"Using Excel file: {excel_file}")
        
        # Get credentials securely
        # username = input("Enter your PMK username: ").strip()
        username = "itof073"
        password = "Nekbarali2585@"
        # password = getpass.getpass("Enter your PMK password: ").strip()
        
        if not username or not password:
            raise ValueError("Username and password are required")
            
        # Initialize processor with headless mode off for visibility
        print("\nInitializing...")
        processor = ExcelMemberCompleteProcessor(excel_file, headless=False)
        
        try:
            # Run the batch processing
            print("\nStarting member data update process...")
            processor.process_all_members(
                username=username,
                password=password
            )
            
        except KeyboardInterrupt:
            print("\nProcess interrupted by user.")
            
        except Exception as e:
            print(f"\n❌ An error occurred: {str(e)}")
            if hasattr(processor, 'close'):
                processor.close()
            
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        print("\nUsage: python combined.py [path/to/member_list.xlsx]")
        print("If no file is specified, 'member_list.xlsx' in the current directory will be used.")
    
    input("\nPress Enter to exit...")