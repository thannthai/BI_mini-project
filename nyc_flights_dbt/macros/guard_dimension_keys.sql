{% macro preflight_dimension_rekey() %}
    {% if execute and flags.WHICH in ['run', 'build'] %}
        {% set rekey = var('allow_dimension_rekey', false) is sameas true %}
        {% if rekey %}
            {% if var('batch_start', none) is not none or var('batch_end', none) is not none %}
                {{ exceptions.raise_compiler_error('Bỏ biến batch khi dùng allow_dimension_rekey.') }}
            {% endif %}
            {% for name in ['dim_airline', 'dim_airport', 'dim_plane', 'dim_weather', 'fact_flight'] %}
                {% if not flags.FULL_REFRESH or ('model.' ~ project_name ~ '.' ~ name) not in selected_resources %}
                    {{ exceptions.raise_compiler_error(
                        'allow_dimension_rekey yêu cầu --full-refresh và chọn Fact cùng các dimension có thể đổi khóa.'
                    ) }}
                {% endif %}
            {% endfor %}
        {% endif %}

        {% set fact = api.Relation.create(database=target.database, schema=target.schema, identifier='fact_flight') %}
        DECLARE @fact_id INT = OBJECT_ID(N'{{ escape_single_quotes(fact | string) }}', N'U');
        IF @fact_id IS NOT NULL
        BEGIN
            DECLARE @pending BIT = 0;
            IF EXISTS (
                SELECT 1 FROM sys.extended_properties
                WHERE class = 1 AND major_id = @fact_id AND minor_id = 0
                  AND name = N'dbt_dimension_rekey_pending'
            )
                SET @pending = 1;

            {% if rekey %}
                -- Dấu nằm trên bảng Fact cũ và tự mất khi phiên bản mới thay thế bảng cũ.
                IF @pending = 0
                    EXEC sys.sp_addextendedproperty
                        @name = N'dbt_dimension_rekey_pending', @value = 1,
                        @level0type = N'SCHEMA', @level0name = N'{{ escape_single_quotes(target.schema) }}',
                        @level1type = N'TABLE', @level1name = N'fact_flight';
            {% else %}
                IF @pending = 1
                    THROW 51011, 'A dimension rekey did not replace Fact. Rerun the coordinated full refresh or restore the backup.', 1;
            {% endif %}
        END;
    {% endif %}
{% endmacro %}

{% macro begin_dimension_key_check(columns) %}
    {% set previous_dimension = load_cached_relation(this) if execute else none %}
    {% set fact = this.incorporate(path={'identifier': 'fact_flight'}) %}
    {% if execute and load_cached_relation(fact) is not none %}
        {% if var('allow_dimension_rekey', false) is sameas true %}
            {{ return('') }}
        {% elif previous_dimension is none %}
            {{ exceptions.raise_compiler_error(
                'Dimension bị thiếu khi đã có fact_flight. Cần full refresh Fact và dimension cùng nhau.'
            ) }}
        {% else %}
            DROP TABLE IF EXISTS #dbt_previous_dimension_keys;
            SELECT {{ columns | join(', ') }}
            INTO #dbt_previous_dimension_keys
            FROM {{ previous_dimension }};
        {% endif %}
    {% endif %}
{% endmacro %}

{% macro finish_dimension_key_check(columns) %}
    {% if execute %}
        -- Hook chạy trong transaction của adapter. THROW hoàn tác việc thay dimension này.
        IF OBJECT_ID('tempdb..#dbt_previous_dimension_keys') IS NOT NULL
        BEGIN
            IF EXISTS (
                SELECT {{ columns | join(', ') }} FROM #dbt_previous_dimension_keys
                EXCEPT
                SELECT {{ columns | join(', ') }} FROM {{ this }}
            )
                THROW 51010, 'Dimension key mapping changed. Rebuild Fact and dimensions together with --full-refresh and allow_dimension_rekey.', 1;

            DROP TABLE #dbt_previous_dimension_keys;
        END;
    {% endif %}
{% endmacro %}
