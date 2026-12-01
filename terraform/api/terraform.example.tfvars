# Copia a terraform.tfvars (ignorado por Git).
cuenta_aws_esperada = "888513851640"

# Opcional: si se omite, el secreto se crea vacio y se carga con:
#   aws secretsmanager put-secret-value --secret-id ceiba-retail/dw-url --secret-string "postgresql://..."
# dw_url = "postgresql://USUARIO:CLAVE@HOST/neondb?sslmode=require"
