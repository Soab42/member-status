# PMK Member Data Updater Web UI

This project provides a web-based user interface for the PMK Member Data Updater script. It allows you to upload an Excel file, enter your credentials, and run the data update process from a browser.

## How to Run Locally

1.  **Install Dependencies:**
    Open a terminal or command prompt in the project directory and install the required Python packages:
    ```bash
    pip install -r requirements.txt
    ```

2.  **Run the Web Server:**
    Start the FastAPI server using uvicorn:
    ```bash
    uvicorn main:app --reload
    ```

3.  **Open the Web UI:**
    Open your web browser and navigate to:
    [http://127.0.0.1:8000](http://127.0.0.1:8000)

4.  **Use the Application:**
    -   Enter your username and password.
    -   Upload the `member_list.xlsx` file.
    -   Click "Start Process".
    -   The progress will be displayed in the status box.

## How to Host on a VPS (Linux)

Hosting this application on a Virtual Private Server (VPS) will make it accessible over the internet. These instructions are for a typical Linux VPS (e.g., Ubuntu).

### 1. Initial Server Setup

-   Connect to your VPS via SSH.
-   Update your package manager:
    ```bash
    sudo apt update && sudo apt upgrade -y
    ```
-   Install Python, pip, and other necessary tools:
    ```bash
    sudo apt install python3-pip python3-dev build-essential libssl-dev libffi-dev python3-venv -y
    ```

### 2. Deploy Your Application

-   **Clone your project:**
    Clone your project repository to the VPS. If you're not using Git, you can upload the files using `scp` or `sftp`.
    ```bash
    git clone <your-repo-url>
    cd <your-project-directory>
    ```

-   **Create a Virtual Environment:**
    It's a best practice to use a virtual environment for your project's dependencies.
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```

-   **Install Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

### 3. Set up Gunicorn

Gunicorn is a robust WSGI server that will run your FastAPI application.

-   **Install Gunicorn:**
    ```bash
    pip install gunicorn
    ```

-   **Test Gunicorn:**
    You can test if Gunicorn can serve your app:
    ```bash
    gunicorn -w 4 -k uvicorn.workers.UvicornWorker main:app
    ```
    This will start the server. You can stop it with `Ctrl+C`.

### 4. Create a Systemd Service

To ensure your application runs continuously and restarts automatically, create a systemd service.

-   **Create a service file:**
    ```bash
    sudo nano /etc/systemd/system/pmk-updater.service
    ```

-   **Add the following content:**
    Replace `<your-user>` and `<path-to-your-project>` with your actual username and project path.

    ```ini
    [Unit]
    Description=PMK Updater Gunicorn Service
    After=network.target

    [Service]
    User=<your-user>
    Group=www-data
    WorkingDirectory=<path-to-your-project>
    ExecStart=<path-to-your-project>/venv/bin/gunicorn -w 4 -k uvicorn.workers.UvicornWorker main:app

    [Install]
    WantedBy=multi-user.target
    ```

-   **Start and Enable the Service:**
    ```bash
    sudo systemctl start pmk-updater
    sudo systemctl enable pmk-updater
    ```

### 5. Set up Nginx as a Reverse Proxy

Nginx will sit in front of your application and forward requests to Gunicorn. This is more secure and efficient.

-   **Install Nginx:**
    ```bash
    sudo apt install nginx -y
    ```

-   **Create an Nginx Configuration File:**
    ```bash
    sudo nano /etc/nginx/sites-available/pmk-updater
    ```

-   **Add the following configuration:**
    Replace `your_domain_or_ip` with your server's domain name or IP address.

    ```nginx
    server {
        listen 80;
        server_name your_domain_or_ip;

        location / {
            proxy_pass http://127.0.0.1:8000;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        }
    }
    ```

-   **Enable the Nginx Configuration:**
    ```bash
    sudo ln -s /etc/nginx/sites-available/pmk-updater /etc/nginx/sites-enabled
    sudo nginx -t  # Test the configuration
    sudo systemctl restart nginx
    ```

### 6. Configure Firewall

-   Allow Nginx through the firewall:
    ```bash
    sudo ufw allow 'Nginx Full'
    ```

Your application should now be accessible at your server's domain name or IP address.
# member-status
