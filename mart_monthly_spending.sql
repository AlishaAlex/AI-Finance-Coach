-- models/marts/mart_monthly_spending.sql
-- Business-ready analytics mart: monthly spend by user + category
-- Powers the dashboard spending charts and Claude context injection

{{ config(materialized='table') }}

with transactions as (
    select * from {{ ref('stg_transactions') }}
    where transaction_type = 'debit'
),

accounts as (
    select id as account_id, user_id
    from {{ source('finance_coach', 'accounts') }}
),

categories as (
    select id as category_id, name as category_name, color_hex
    from {{ source('finance_coach', 'categories') }}
),

joined as (
    select
        a.user_id,
        t.transaction_month,
        t.transaction_year,
        coalesce(c.category_name, 'Uncategorized')  as category_name,
        c.color_hex,
        count(*)                                     as transaction_count,
        sum(t.amount)                                as total_spent,
        avg(t.amount)                                as avg_transaction_amount,
        min(t.transaction_date)                      as first_transaction_date,
        max(t.transaction_date)                      as last_transaction_date
    from transactions t
    left join accounts    a on t.account_id  = a.account_id
    left join categories  c on t.category_id = c.category_id
    group by
        a.user_id,
        t.transaction_month,
        t.transaction_year,
        c.category_name,
        c.color_hex
),

with_budget_comparison as (
    select
        j.*,
        b.amount_limit                              as budget_limit,
        case
            when b.amount_limit is null then null
            when j.total_spent > b.amount_limit then 'over_budget'
            when j.total_spent > b.amount_limit * 0.8 then 'near_limit'
            else 'on_track'
        end                                         as budget_status,
        round(
            (j.total_spent / nullif(b.amount_limit, 0)) * 100, 1
        )                                           as budget_utilization_pct
    from joined j
    left join {{ source('finance_coach', 'budgets') }} b
        on j.user_id     = b.user_id
       and j.category_name = (
               select name from {{ source('finance_coach', 'categories') }}
               where id = b.category_id
           )
       and j.transaction_month between b.start_date and coalesce(b.end_date, '9999-12-31')
)

select * from with_budget_comparison
order by user_id, transaction_month desc, total_spent desc
