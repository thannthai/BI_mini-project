{% macro monthly_flight_batch() %}
    {% set start = var('batch_start', none) %}
    {% set end = var('batch_end', none) %}
    {% set incremental = is_incremental() %}

    {% if start is none and end is none %}
        {% if incremental and flags.WHICH in ['run', 'build'] %}
            {{ exceptions.raise_compiler_error(
                'fact_flight incremental cần batch_start và batch_end (ngày 01 của hai tháng liên tiếp).'
            ) }}
        {% endif %}
        {{ return(none) }}
    {% endif %}

    {% set first_of_month = '[0-9]{4}-(0[1-9]|1[0-2])-01' %}
    {% if start is not string or end is not string
          or not modules.re.fullmatch(first_of_month, start)
          or not modules.re.fullmatch(first_of_month, end) %}
        {{ exceptions.raise_compiler_error('batch_start và batch_end phải có dạng YYYY-MM-01.') }}
    {% endif %}

    {% set year = start[0:4] | int %}
    {% set month = start[5:7] | int %}
    {% set next_year = year + 1 if month == 12 else year %}
    {% set next_month = 1 if month == 12 else month + 1 %}
    {% if year < 1 or end != '%04d-%02d-01' | format(next_year, next_month) %}
        {{ exceptions.raise_compiler_error('batch_end phải là đầu tháng liền sau batch_start.') }}
    {% endif %}

    {% if execute and not incremental and flags.WHICH in ['run', 'build'] %}
        {{ exceptions.raise_compiler_error(
            'Bỏ biến batch khi khởi tạo hoặc --full-refresh. Fact sẽ nạp toàn bộ staging hiện có.'
        ) }}
    {% endif %}

    {{ return((start, end)) }}
{% endmacro %}
