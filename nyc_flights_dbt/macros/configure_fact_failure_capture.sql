{% macro configure_fact_failure_capture(rule_name) %}
    {% set audit_run = var('_fact_failure_audit_run', none) %}
    {% if audit_run is not none %}
        {% if audit_run is not string or not modules.re.fullmatch('[0-9a-f]{32}', audit_run) %}
            {{ exceptions.raise_compiler_error('Mã lưu lỗi Fact phải là UUID hex 32 ký tự.') }}
        {% endif %}
        {{ config(alias=rule_name ~ '_' ~ audit_run, store_failures=true, store_failures_as='table') }}
    {% endif %}
{% endmacro %}
