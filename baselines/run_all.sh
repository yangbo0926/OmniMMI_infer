#!/bin/bash

# Define the file path
FILE="/home/dyvm6xra/dyvm6xrauser36/Projects/streaming_video_understanding/qwen3vl-8b_20260314_01"

# Loop indefinitely
while true; do
    # Check if the file exists
    if [ -e "$FILE" ]; then
        echo "Checkpoint exists. Running the command..."
        # Replace the following line with the command you want to run
        # sleep 30
        bash run_ap.sh
        bash run_md.sh
        bash run_sg.sh
        bash run_si.sh
        bash run_pa.sh
        # bash run_pt.sh
        
        # Optionally break the loop if you only want to run the command once
        break
    else
        echo "Checkpoint does not exist. Checking again..."
    fi
    
    # Wait for a specified amount of time before checking again
    sleep 5
done
