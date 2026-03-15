benchmark_name="pa"
cache_dir="./cache_dir"
input_dir="/scratch/dyvm6xra/dyvm6xrauser36/stream_benchs_datasets/OmniMMI"
video_dir="${input_dir}"
questions_file="${input_dir}/proactive_alerting.json"
output_dir="../results"
num_tasks=8

gpu_list="${CUDA_VISIBLE_DEVICES:-0}"
IFS=',' read -ra GPULIST <<< "$gpu_list"

CHUNKS=${#GPULIST[@]}


model_names=("qwen3vl-8b-online")


for i in "${!model_names[@]}"; do
    model_name="${model_names[$i]}"
    
    output_file=${output_dir}/${benchmark_name}_${model_name}.jsonl
    # output_file=${output_dir}/${benchmark_name}_${model_name}_llama.jsonl

    python ../evaluations/evaluate.py \
        --model_name ${model_name} \
        --benchmark_name ${benchmark_name} \
        --pred_path ${output_file} \
        --output_dir ${output_dir} \
        --num_tasks ${num_tasks}
done
