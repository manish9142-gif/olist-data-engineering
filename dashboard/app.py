
import streamlit as st
from google.cloud import bigquery
import pandas as pd
from google.oauth2 import service_account
credentials = service_account.Credentials.from_service_account_info(
    dict(st.secrets["gcp_service_account"])
)

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Olist Analytics Dashboard",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Olist E-commerce Analytics Dashboard")

# --------------------------------------------------
# BIGQUERY CONNECTION
# --------------------------------------------------

@st.cache_resource
def get_client():
    credentials = service_account.Credentials.from_service_account_info(
        st.secrets["gcp_service_account"]
    )

    return bigquery.Client(
        project="de-practice-518609",
        credentials=credentials
    )

@st.cache_data(ttl=600)
def load_data():
    client = get_client()

    query = """
    SELECT
        m.*,
        c.customer_state
    FROM `de-practice-518609.production.mart_order_summary` m
    LEFT JOIN `de-practice-518609.production.dim_customers` c
        ON m.customer_id = c.customer_id
    """

    return client.query(query).to_dataframe()


df = load_data()

# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------

st.sidebar.header("Dashboard Filters")

if st.sidebar.button("Reset Filters"):
    st.rerun()

df["order_date"] = pd.to_datetime(df["order_date"])

min_date = df["order_date"].min().date()
max_date = df["order_date"].max().date()

date_range = st.sidebar.date_input(
    "Select Order Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

statuses = sorted(df["order_status"].dropna().unique())

selected_statuses = st.sidebar.multiselect(
    "Select Order Status",
    statuses,
    default=statuses
)

states = sorted(df["customer_state"].dropna().unique())

selected_states = st.sidebar.multiselect(
    "Select Customer State",
    states,
    default=states
)

# Apply filters to main dataframe

df = df[df["customer_state"].isin(selected_states)]

if len(date_range) == 2:
    df = df[
        (df["order_date"].dt.date >= date_range[0]) &
        (df["order_date"].dt.date <= date_range[1])
    ]

df = df[df["order_status"].isin(selected_statuses)]

# --------------------------------------------------
# CONNECTION STATUS
# --------------------------------------------------

st.success("Connected to BigQuery successfully!")

# --------------------------------------------------
# OVERVIEW KPIs
# --------------------------------------------------

st.subheader("Business Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Orders",
    f"{df['order_id'].nunique():,}"
)

col2.metric(
    "Product Value",
    f"R$ {df['total_product_value'].sum():,.2f}"
)

col3.metric(
    "Payment Value",
    f"R$ {df['total_payment_value'].sum():,.2f}"
)

average_review = df["average_review_score"].mean()

col4.metric(
    "Average Review",
    f"{average_review:.2f}/5" if pd.notna(average_review) else "N/A"
)

# --------------------------------------------------
# DAILY ORDERS
# --------------------------------------------------

st.subheader("📈 Daily Orders")

daily_orders = (
    df.groupby("order_date")["order_id"]
    .nunique()
    .reset_index(name="total_orders")
)

st.line_chart(
    daily_orders,
    x="order_date",
    y="total_orders"
)

# --------------------------------------------------
# ORDER STATUS
# --------------------------------------------------

st.subheader("📊 Order Status")

status_counts = df["order_status"].value_counts()

st.bar_chart(status_counts)

# --------------------------------------------------
# RAW DATA PREVIEW
# --------------------------------------------------

st.subheader("📋 Raw Data Preview")

st.dataframe(
    df.head(20),
    use_container_width=True
)

# --------------------------------------------------
# DELIVERY ANALYSIS
# --------------------------------------------------

st.subheader("📦 Delivery Analysis")


@st.cache_data(ttl=600)
def load_delivery_data():
    client = get_client()

    query = """
        SELECT
            f.order_id,
            f.delivery_days,
            f.delivery_delay_days,
            f.order_status,
            c.customer_state,
            f.order_purchase_timestamp
        FROM `de-practice-518609.production.fact_orders` f
        LEFT JOIN `de-practice-518609.production.dim_customers` c
            ON f.customer_id = c.customer_id
    """

    return client.query(query).to_dataframe()


delivery_df = load_delivery_data()

delivery_df["order_purchase_timestamp"] = pd.to_datetime(
    delivery_df["order_purchase_timestamp"]
)

if len(date_range) == 2:
    delivery_df = delivery_df[
        (delivery_df["order_purchase_timestamp"].dt.date >= date_range[0]) &
        (delivery_df["order_purchase_timestamp"].dt.date <= date_range[1])
    ]

delivery_df = delivery_df[
    delivery_df["order_status"].isin(selected_statuses) &
    delivery_df["customer_state"].isin(selected_states)
]

completed = delivery_df.dropna(subset=["delivery_days"])

col1, col2, col3 = st.columns(3)

col1.metric(
    "Delivered Orders",
    f"{len(completed):,}"
)

avg_delivery = completed["delivery_days"].mean()

col2.metric(
    "Average Delivery Days",
    f"{avg_delivery:.1f}" if pd.notna(avg_delivery) else "N/A"
)

delayed = completed[
    completed["delivery_delay_days"] > 0
]

col3.metric(
    "Delayed Orders",
    f"{len(delayed):,}"
)

# --------------------------------------------------
# CUSTOMER ANALYSIS
# --------------------------------------------------

st.subheader("👥 Customer Analysis")


@st.cache_data(ttl=600)
def load_customer_data():
    client = get_client()

    query = """
        SELECT
            c.customer_unique_id,
            c.customer_state,
            f.order_status,
            f.order_purchase_timestamp
        FROM `de-practice-518609.production.fact_orders` f
        LEFT JOIN `de-practice-518609.production.dim_customers` c
            ON f.customer_id = c.customer_id
    """

    return client.query(query).to_dataframe()


customer_df = load_customer_data()

customer_df["order_purchase_timestamp"] = pd.to_datetime(
    customer_df["order_purchase_timestamp"]
)

if len(date_range) == 2:
    customer_df = customer_df[
        (customer_df["order_purchase_timestamp"].dt.date >= date_range[0]) &
        (customer_df["order_purchase_timestamp"].dt.date <= date_range[1])
    ]

customer_df = customer_df[
    customer_df["order_status"].isin(selected_statuses) &
    customer_df["customer_state"].isin(selected_states)
]

col1, col2 = st.columns(2)

col1.metric(
    "Total Unique Customers",
    f"{customer_df['customer_unique_id'].nunique():,}"
)

col2.metric(
    "Customer States",
    f"{customer_df['customer_state'].nunique():,}"
)

st.subheader("Customers by State")

customers_by_state = (
    customer_df.groupby("customer_state")["customer_unique_id"]
    .nunique()
    .reset_index(name="total_customers")
    .sort_values("total_customers", ascending=False)
)

st.bar_chart(
    customers_by_state,
    x="customer_state",
    y="total_customers"
)

# --------------------------------------------------
# REVIEWS ANALYSIS
# --------------------------------------------------

st.subheader("⭐ Reviews Analysis")


@st.cache_data(ttl=600)
def load_review_data():
    client = get_client()

    query = """
        SELECT
            r.order_id,
            r.review_score,
            f.order_status,
            f.order_purchase_timestamp,
            c.customer_state
        FROM `de-practice-518609.production.fact_order_reviews` r
        LEFT JOIN `de-practice-518609.production.fact_orders` f
            ON r.order_id = f.order_id
        LEFT JOIN `de-practice-518609.production.dim_customers` c
            ON f.customer_id = c.customer_id
    """

    return client.query(query).to_dataframe()


review_df = load_review_data()

review_df["order_purchase_timestamp"] = pd.to_datetime(
    review_df["order_purchase_timestamp"]
)

if len(date_range) == 2:
    review_df = review_df[
        (review_df["order_purchase_timestamp"].dt.date >= date_range[0]) &
        (review_df["order_purchase_timestamp"].dt.date <= date_range[1])
    ]

review_df = review_df[
    review_df["order_status"].isin(selected_statuses) &
    review_df["customer_state"].isin(selected_states)
]

total_reviews = len(review_df)

average_rating = review_df["review_score"].mean()

col1, col2 = st.columns(2)

col1.metric(
    "Total Reviews",
    f"{total_reviews:,}"
)

col2.metric(
    "Average Rating",
    f"{average_rating:.2f}/5"
    if total_reviews > 0 and pd.notna(average_rating)
    else "N/A"
)

st.subheader("Review Score Distribution")

review_distribution = (
    review_df.groupby("review_score")
    .size()
    .reset_index(name="total_reviews")
    .sort_values("review_score")
)

st.bar_chart(
    review_distribution,
    x="review_score",
    y="total_reviews"
)

st.dataframe(
    review_distribution,
    use_container_width=True
)

# --------------------------------------------------
# MONTHLY SALES ANALYSIS
# --------------------------------------------------

st.subheader("💰 Monthly Sales Analysis")

monthly_sales = df.copy()

monthly_sales["order_date"] = pd.to_datetime(
    monthly_sales["order_date"]
)

monthly_sales["month"] = (
    monthly_sales["order_date"]
    .dt.to_period("M")
    .astype(str)
)

monthly_sales = (
    monthly_sales.groupby("month")
    .agg(
        product_value=("total_product_value", "sum"),
        payment_value=("total_payment_value", "sum")
    )
    .reset_index()
)

st.subheader("Monthly Product Value")

st.line_chart(
    monthly_sales,
    x="month",
    y="product_value"
)

st.subheader("Monthly Payment Value")

st.line_chart(
    monthly_sales,
    x="month",
    y="payment_value"
)

st.dataframe(
    monthly_sales,
    use_container_width=True
)

# --------------------------------------------------
# PRODUCT CATEGORY ANALYSIS
# --------------------------------------------------

st.subheader("📦 Product Category Analysis")


@st.cache_data(ttl=600)
def load_category_data():
    client = get_client()

    query = """
        SELECT
            oi.order_id,
            COALESCE(p.product_category_name_english, 'Unknown') AS category,
            oi.price AS product_value,
            f.order_status,
            f.order_purchase_timestamp,
            c.customer_state
        FROM `de-practice-518609.production.fact_order_items` oi
        LEFT JOIN `de-practice-518609.production.fact_orders` f
            ON oi.order_id = f.order_id
        LEFT JOIN `de-practice-518609.production.dim_products` p
            ON oi.product_id = p.product_id
        LEFT JOIN `de-practice-518609.production.dim_customers` c
            ON f.customer_id = c.customer_id
    """

    return client.query(query).to_dataframe()


category_df = load_category_data()

category_df["order_purchase_timestamp"] = pd.to_datetime(
    category_df["order_purchase_timestamp"]
)

if len(date_range) == 2:
    category_df = category_df[
        (category_df["order_purchase_timestamp"].dt.date >= date_range[0]) &
        (category_df["order_purchase_timestamp"].dt.date <= date_range[1])
    ]

category_df = category_df[
    category_df["order_status"].isin(selected_statuses) &
    category_df["customer_state"].isin(selected_states)
]

category_df = (
    category_df.groupby("category")
    .agg(
        total_orders=("order_id", "nunique"),
        product_value=("product_value", "sum")
    )
    .reset_index()
    .sort_values("product_value", ascending=False)
)

col1, col2 = st.columns(2)

col1.metric(
    "Product Categories",
    f"{len(category_df):,}"
)

col2.metric(
    "Total Product Value",
    f"R$ {category_df['product_value'].sum():,.2f}"
)

st.subheader("Top 10 Categories by Product Value")

st.bar_chart(
    category_df.head(10),
    x="category",
    y="product_value"
)

st.dataframe(
    category_df,
    use_container_width=True
)
