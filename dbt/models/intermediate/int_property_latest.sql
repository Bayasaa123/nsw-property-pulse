with sales as (

    select * from {{ ref('stg_property_sales') }}

),

ranked as (

    select
        *,
        row_number() over (
            partition by property_id
            order by contract_date desc, download_ts desc
        ) as sale_rank
    from sales

)

select 
    property_id,
    address,
    suburb,
    postcode,
    area_sqm,
    property_type,
    primary_purpose,
    legal_description,
    contract_date as last_sale_date
from ranked
where sale_rank = 1