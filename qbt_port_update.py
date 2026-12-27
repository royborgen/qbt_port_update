#!/usr/bin/env python3
import sys
import os
import configparser
import docker
import requests
from datetime import datetime

#A function that checks execution arguments and exits
def checkargs():
    script_name = "qBittorrent Port Update"
    version = "2.2.0"
    if len(sys.argv) !=1:
        if sys.argv[1] == "--help" or sys.argv[1] == "-h":
            print(f"Usage: {sys.argv[0]} [OPTION]")
            print("Fetches the forwarded port from a running Gluetun container and")
            print("dynamically updates the qBittorrent container's configuration to use this port.")
            print("")
            print("-v, --version   Display version information")
            print("-h, --help      Display this help text")
            print("")
            exit()

        if  sys.argv[1] == "--version" or sys.argv[1] == "-v":
            print(f"{script_name}")
            print(f"v.{version}")
            print("")
            exit()

        print(f"Usage: {sys.argv[0]} [OPTION]")
        print("Fetches the forwarded port from a running Gluetun container and")
        print("dynamically updates the qBittorrent container's configuration to use this port.")
        print("")
        exit()
    

#A function that tries to read port_update.conf from the scripts execution folder or /config
def readConfigFile():
    config = configparser.ConfigParser(interpolation=None)
    
    #config file in scripts execution folder will be prioritized
    if os.path.isfile("./port_update.conf"):
        config.read("./port_update.conf")
        return config
    
    #check if there is a config file in /config (docker containers configuration folder) 
    if os.path.isfile("/config/port_update.conf"):
        config.read("/config/port_update.conf")
        return config
    
    return False
   

#A functon that prints and logs to file
def log(log_type, line):
    envvars = check_envvars()
    if envvars: 
        createLogFile = os.environ['CREATE_LOG_FILE']
        logfile = os.environ['LOGFILE']
        loglevel = os.environ.get('LOGLEVEL', 'INFO')
        timeformat = os.environ['LOGTIMEFORMAT']
    else: 
        config = readConfigFile()

        createLogFile = config["logging"]["createLogFile"]
        timeformat = config["logging"]["logTimeFormat"]
        loglevel = config["logging"].get("logLevel", "INFO")
        logfile = config["logging"]["logfile"]
    
    log_type = log_type.upper()
    loglevel = loglevel.upper()
    currtime = datetime.now().strftime(timeformat)
    
    match loglevel:
        case "DEBUG": 
            print(f"{currtime} - {log_type} - {line}")
            
            if createLogFile == "yes": 
                with open(logfile, 'a', newline='') as f:
                    f.write(f"{currtime} - {log_type} - {line}\n")


        case "INFO": 
            if loglevel == log_type or log_type == "ERROR": 
                print(f"{currtime} - {log_type} - {line}")
    
            if createLogFile == "yes": 
                with open(logfile, 'a', newline='') as f:
                    f.write(f"{currtime} - {log_type} - {line}\n")


# A function that checks if environment variables are set for either option 1 or option 2
def check_envvars():
    # Dictionary of environment variables for each option
    envvars_dict = {
        1: [
            "PATH_GLUETUN",
            "PATH_QBITTORRENT",
            "QBT_CONTAINER_ID",
            "CREATE_LOG_FILE",
            "LOGFILE",
            "LOGTIMEFORMAT"
        ],
        2: [
            "GLUETUN_IP",
            "GLUETUN_PORT",
            "GLUETUN_USER",
            "GLUETUN_PASS",
            "PATH_QBITTORRENT",
            "QBT_CONTAINER_ID",
            "CREATE_LOG_FILE",
            "LOGFILE",
            "LOGTIMEFORMAT"
        ],
        3: [
            "GLUETUN_IP",
            "GLUETUN_PORT",
            "GLUETUN_APIKEY",
            "PATH_QBITTORRENT",
            "QBT_CONTAINER_ID",
            "CREATE_LOG_FILE",
            "LOGFILE",
            "LOGTIMEFORMAT"
        ],
        4: [
            "GLUETUN_IP",
            "GLUETUN_PORT",
            "PATH_QBITTORRENT",
            "QBT_CONTAINER_ID",
            "CREATE_LOG_FILE",
            "LOGFILE",
            "LOGTIMEFORMAT"
        ]
    }

    # Port file takes priority
    if os.environ.get("PATH_GLUETUN"):
        option = 1

    else:
        # Authentication method (default: basic)
        gluetun_auth = os.environ.get("GLUETUN_AUTH", "basic").lower()

        if gluetun_auth == "basic":
            option = 2

        elif gluetun_auth == "apikey":
            option = 3

        elif gluetun_auth == "none":
            option = 4

        else:
            return False

    # Check if all required environment variables are set
    return all(os.environ.get(var) for var in envvars_dict[option])


#A function that checks values in the config file

def check_config():

    # Try to read config file
    config = readConfigFile()

    if not config:
        return False

    # Common configuration options
    required_options = {
        "paths": ["qbittorrent"],
        "docker": ["container_id"],
        "logging": ["createlogfile", "logfile", "logtimeformat"]
    }

    # Check common sections and options
    for section, options in required_options.items():

        if not config.has_section(section):
            return False

        for option in options:
            if not config.has_option(section, option):
                return False

    
    # Option 1: Gluetun forwarded_port file
    if config.get("paths", "gluetun", fallback="").strip():
        return True

    # Option 2: Gluetun Control Server
    if not config.has_section("gluetun"):
        return False

    # Required Control Server settings
    gluetun_options = ["gluetun_ip", "gluetun_port"]

    for option in gluetun_options:
        if not config.has_option("gluetun", option):
            return False

    # Authentication method (default: basic for backwards compatibility)
    gluetun_auth = config.get("gluetun", "gluetun_auth", fallback="basic").lower()

    if gluetun_auth == "basic":
        print("here")
        auth_options = ["gluetun_user", "gluetun_pass"]

    elif gluetun_auth == "apikey":
        auth_options = ["gluetun_apikey"]

    elif gluetun_auth == "none":
        auth_options = []

    else:
        return False

    # Check authentication options
    for option in auth_options:
        if not config.has_option("gluetun", option):
            return False
    
    return True


#a function that loads config from env-vars or port_update.conf
def load_config():

    # Check environment variables first
    if check_envvars():

        log("debug", "Loading configuration from environment variables")

        settings = {
            "qbt_path": os.environ['PATH_QBITTORRENT'],
            "container_id": os.environ['QBT_CONTAINER_ID'],
            "gluetun_path": os.environ.get('PATH_GLUETUN'),
            "gluetun_ip": os.environ.get('GLUETUN_IP'),
            "gluetun_port": os.environ.get('GLUETUN_PORT'),

            # Authentication (default: basic for backwards compatibility)
            "gluetun_auth": os.environ.get('GLUETUN_AUTH', 'basic').lower(),
            "gluetun_apikey": os.environ.get('GLUETUN_APIKEY'),
            "gluetun_user": os.environ.get('GLUETUN_USER'),
            "gluetun_pass": os.environ.get('GLUETUN_PASS')
        }

    else:

        log("debug", "Loading configuration from port_update.conf")

        # Validate config file before loading settings
        if not check_config():
            log("ERROR", "Invalid configuration in port_update.conf")
            exit()

        config = readConfigFile()

        # Common settings
        settings = {
            "qbt_path": config["paths"]["qbittorrent"],
            "container_id": config["docker"]["container_id"],
            "gluetun_path": config["paths"].get("gluetun"),

            # Default values when [gluetun] is not configured
            "gluetun_ip": None,
            "gluetun_port": None,
            "gluetun_auth": "basic",
            "gluetun_apikey": None,
            "gluetun_user": None,
            "gluetun_pass": None
        }

        # Load Gluetun Control Server settings if section exists
        if config.has_section("gluetun"):

            settings.update({
                "gluetun_ip": config["gluetun"].get("gluetun_ip"),
                "gluetun_port": config["gluetun"].get("gluetun_port"),
                "gluetun_auth": config["gluetun"].get("gluetun_auth", "basic").lower(),
                "gluetun_apikey": config["gluetun"].get("gluetun_apikey"),
                "gluetun_user": config["gluetun"].get("gluetun_user"),
                "gluetun_pass": config["gluetun"].get("gluetun_pass")
            })

    return settings


#a function that checks if file paths exist
def file_exist(filepath):
    log("debug", f"Verifying the presence of {filepath}")
    if os.path.isfile(filepath): 
        log("debug", f"Found {filepath}")
        return True
    else: 
        log("error", f"Did not find {filepath}")
        return False

#a function that fetches forward port from gluetun's forwarded_port file or via the control server api
def check_gluetun_port(gluetun_path=None,gluetun_ip=None,gluetun_port=None,
                       gluetun_auth=None,gluetun_apikey=None,gluetun_user=None,gluetun_pass=None):

    #by default we only fetch from gluetun's forwarded_port file if it the variable is set
    if gluetun_path:
        log("debug", f"Fetching port from {gluetun_path}")
        try:
            with open(gluetun_path, 'r') as file:
                port = str(file.readline().strip())

        except Exception as e:
            log("error", f"Unable to fetch port from {gluetun_path}: {str(e)}")
            exit()

        return port

    #if noe we check what gluetun auth we are using
    elif gluetun_auth == "none":
        request_auth = {}

    elif gluetun_auth == "basic":
        request_auth = {"auth": (gluetun_user, gluetun_pass)}

    elif gluetun_auth == "apikey":
        request_auth = {"headers": {"X-API-Key": gluetun_apikey}}

    else:
        log("error", "gluetun_auth can only contain none, basic or apikey")
        exit()
    
    #try to connect to gluetun control server to fetch port
    try:
        log("debug", f"Fetching forwarded port from Gluetun Control Server at {gluetun_ip}:{gluetun_port}")
        log("debug", f"Using authentication type: {gluetun_auth}")
        response = requests.get(f'http://{gluetun_ip}:{gluetun_port}/v1/portforward',timeout=10,**request_auth)

    except Exception as e:
        log("error", f"Unable to fetch forwarded port from Gluetun Control Server: {str(e)}")
        exit()

    if response.status_code == 200:
        data = response.json()
        port = data['port']
        
        return port

    elif response.status_code == 401:
        log("error", "Unable to fetch forwarded port from Gluetun Control Server: 401 Unauthorized")
        exit()

    elif response.status_code == 403:
        log("error", "Unable to fetch forwarded port from Gluetun Control Server: 403 Forbidden")
        exit()

    else:
        return False

#a function that fetches fetches config and calles update_qbittorrent_port
def update_port():

    # Load configuration
    settings = load_config()

    # Fetch forwarded port from Gluetun
    if settings["gluetun_ip"]:

        port = check_gluetun_port(
            gluetun_ip=settings["gluetun_ip"],
            gluetun_port=settings["gluetun_port"],
            gluetun_auth=settings["gluetun_auth"],
            gluetun_apikey=settings["gluetun_apikey"],
            gluetun_user=settings["gluetun_user"],
            gluetun_pass=settings["gluetun_pass"]
        )

    else:
        port = check_gluetun_port(
            gluetun_path=settings["gluetun_path"]
        )
    
    log("debug", f"Forwarded port is {port}")   
    # Update qBittorrent configuration

    update_qbittorrent_port(
        port,
        settings["qbt_path"],
        settings["container_id"]
    )

# A function that updates the qbittorrent.conf file with port from function update_port
def update_qbittorrent_port(port, qbt_path, container_id):

    if not port:
        log("ERROR", "Unable to fetch forwarded port from Gluetun")
        exit()

    # Convert port to string
    port = str(port)

    log("debug", f"Reading qBittorrent config file: {qbt_path}")

    try:
        with open(qbt_path, 'r') as file:
            lines = file.readlines()

    except Exception as e:
        log("error", f"Unable to read qBittorrent.conf: {str(e)}")
        exit()

    in_bittorrent_section = False
    updated_lines = []
    found_qbt_port = False
    update = False

    for line in lines:
        # Check if we've entered or left the [BitTorrent] section
        if line.strip() == '[BitTorrent]':
            in_bittorrent_section = True

        elif line.startswith('[') and in_bittorrent_section:
            in_bittorrent_section = False

        # Find Session\Port
        if in_bittorrent_section and 'Session\\Port=' in line:

            log("debug", line.strip())

            old_port = line.split('=', 1)[1].strip()
            found_qbt_port = True

            if old_port != port:

                update = True
                updated_line = f"Session\\Port={port}\n"
                updated_lines.append(updated_line)

                log("info", f"Forwarded port has changed from {old_port} to {port}")

            else:
                updated_lines.append(line)
                log("info", "Forwarded port is unchanged! No changes made to qBittorrent.conf")

        else:
            updated_lines.append(line)

    # Check if Session\Port was found
    if not found_qbt_port:
        log("error", "Could not find Session\\Port in qBittorrent.conf")
        exit()

    # Only restart qBittorrent if the port has changed
    if update:

        docker_qbittorrent("stop", container_id)

        try:
            with open(qbt_path, 'w') as file:
                file.writelines(updated_lines)
            
            log("info", f"Updated qBittorrent.conf with new port")
            log("debug", f"Session\\Port updated with value {port}")

        except Exception as e:
            log("error", f"Error writing to qBittorrent.conf: {str(e)}")

            # Make sure qBittorrent is restarted if writing fails
            docker_qbittorrent("start", container_id)
            exit()

        docker_qbittorrent("start", container_id)


#a function that stops, starts or restarts a docker containers
def docker_qbittorrent(action, container_id):
    client = docker.DockerClient(base_url='unix:///var/run/docker.sock')

    try:
        # Restart the container
        container = client.containers.get(container_id)
        match action: 
            case "stop":
                log("info", f"Stopping container {container_id}") 
                container.stop()
                log("debug", f"Container successfully stopped!")
            case "start":
                log("info", f"Starting container {container_id}") 
                container.start()
                log("debug", f"Container successfully started!")
            case "restart":
                log("info", f"Restarting container {container_id}") 
                container.restart()
                log("debug", f"Container successfully restarted!")
        
        
    except docker.errors.NotFound:
        log("error", f"Container {container_id} not found")
        exit()    
    
    except Exception as e:
        if action == "stop": 
            log("error", f"Error stopping container {container_id}: {str(e)}")
        else: 
            log("error", f"Error {action}ing container {container_id}: {str(e)}")

        exit()    


def main():

    #check arguments, print helptext and exit if invalid
    checkargs()

    # Get the absolute path to the directory containing the script
    script_dir = os.path.dirname(os.path.abspath(__file__))

    # Change the current working directory to the script directory
    os.chdir(script_dir)
    
    if not check_config() and not check_envvars():
            print("Unable to read qBittorrent Port Update configuration!")
            print("Configuration can be set in port_update.conf or as enviroment variables.") 
            print("See https://github.com/royborgen/qbt_port_update for more information.")  
            SystemExit()
    else: 
        log("info", f"qBittorrent Port Update started...")  
        update_port()
        log("info", f"qBittorrent Port Update completed")  

if __name__ == "__main__":
    main()
