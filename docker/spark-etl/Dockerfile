# Imagen para ejecutar los jobs PySpark (glue/jobs) en AWS Fargate cuando AWS Glue no esta disponible.
# Se construye desde la raiz del repositorio:  docker build -f docker/spark-etl/Dockerfile -t ceiba-spark-etl .
FROM apache/spark:3.5.4-python3

USER root

# Conector S3A (versiones alineadas con el Hadoop 3.3.4 que trae Spark 3.5.4)
ADD https://repo1.maven.org/maven2/org/apache/hadoop/hadoop-aws/3.3.4/hadoop-aws-3.3.4.jar /opt/spark/jars/
ADD https://repo1.maven.org/maven2/com/amazonaws/aws-java-sdk-bundle/1.12.262/aws-java-sdk-bundle-1.12.262.jar /opt/spark/jars/
RUN chmod 644 /opt/spark/jars/hadoop-aws-3.3.4.jar /opt/spark/jars/aws-java-sdk-bundle-1.12.262.jar

COPY glue /app/glue
WORKDIR /app

# Credenciales: el rol de la tarea de ECS (nunca claves en la imagen)
ENV SPARK_CONF_S3A="--conf spark.hadoop.fs.s3a.impl=org.apache.hadoop.fs.s3a.S3AFileSystem \
 --conf spark.hadoop.fs.s3a.aws.credentials.provider=com.amazonaws.auth.ContainerCredentialsProvider \
 --conf spark.hadoop.fs.s3a.endpoint.region=us-east-2 \
 --conf spark.hadoop.mapreduce.fileoutputcommitter.algorithm.version=2 \
 --conf spark.ui.enabled=false"

COPY docker/spark-etl/ejecutar.sh /app/ejecutar.sh
RUN chmod +x /app/ejecutar.sh

# Uso: ejecutar.sh <bronze|silver|gold> <argumentos del job...>
ENTRYPOINT ["/app/ejecutar.sh"]
