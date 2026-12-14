# AWS recipes (serverless and microservices)

## Serverless context stack (CDK, TypeScript)
```ts
export class OrderingStack extends Stack {
  constructor(scope: Construct, id: string, props: StackProps) {
    super(scope, id, props);
    const table = new dynamodb.Table(this, 'Orders', {
      partitionKey: { name: 'pk', type: dynamodb.AttributeType.STRING },
      sortKey: { name: 'sk', type: dynamodb.AttributeType.STRING },
      stream: dynamodb.StreamViewType.NEW_IMAGE,            // outbox via stream
      billingMode: dynamodb.BillingMode.PAY_PER_REQUEST,
    });
    const bus = events.EventBus.fromEventBusName(this, 'Bus', 'domain-events');
    const placeOrder = new lambdaNode.NodejsFunction(this, 'PlaceOrder', {
      entry: 'src/modules/ordering/api/place-order.handler.ts',
      architecture: lambda.Architecture.ARM_64, tracing: lambda.Tracing.ACTIVE, timeout: Duration.seconds(10),
      environment: { TABLE: table.tableName, POWERTOOLS_SERVICE_NAME: 'ordering' },
    });
    table.grantReadWriteData(placeOrder);                    // least privilege
    // Outbox relay: DynamoDB stream -> EventBridge Pipe -> bus (filter on outbox items: sk begins_with OUTBOX#)
    new pipes.CfnPipe(this, 'OutboxPipe', { /* source: table.tableStreamArn, target: bus.eventBusArn, filter */ } as any);
  }
}
```
- **Outbox on DynamoDB:** write the aggregate item and an `OUTBOX#<id>` item in one `TransactWriteItems`. The stream plus an EventBridge Pipe publishes to EventBridge.
- **Outbox on Aurora:** an outbox table plus a scheduled Lambda relay, or DMS CDC.
- **Handler = inbound adapter:**
```ts
import { Logger } from '@aws-lambda-powertools/logger';
import { makeIdempotent } from '@aws-lambda-powertools/idempotency';
import { DynamoDBPersistenceLayer } from '@aws-lambda-powertools/idempotency/dynamodb';
const logger = new Logger();
const persistence = new DynamoDBPersistenceLayer({ tableName: process.env.IDEMPOTENCY_TABLE! });
export const handler = makeIdempotent(async (event: APIGatewayProxyEventV2) => {
  const cmd = PlaceOrderSchema.parse(JSON.parse(event.body ?? '{}'));   // validate at the edge
  await placeOrder.execute(cmd);                                        // application use case
  return { statusCode: 202 };
}, { persistenceStore: persistence });
```
- **Python:** `aws_lambda_powertools` (Logger, Tracer, Metrics, `@idempotent`, `BatchProcessor` for SQS partial failures).
- **Sagas:** Step Functions with `Catch` → compensation states; Standard workflows for long processes, Express for high volume.
- **Storage-first:** API Gateway service integration → SQS or EventBridge; no Lambda needed to accept the request.
- **SQS consumers:** `ReportBatchItemFailures`, a DLQ with `maxReceiveCount` 3–5, and alarms on DLQ depth.
- **Cold starts:** provisioned concurrency on latency-critical aliases, SnapStart (Java, Python, .NET), small bundles, ARM64.
- **Security:** one role per function (CDK `grant*`), Secrets Manager/Parameter Store via Powertools Parameters, Cognito or an external IdP with JWT authorizers, Verified Permissions for ABAC.
- **Observability:** Powertools Logger/Tracer/Metrics, X-Ray or ADOT, CloudWatch dashboards and Application Signals SLOs per context.
- **Delivery:** CDK Pipelines or GitHub Actions with OIDC to AWS; Lambda aliases with CodeDeploy canary (`Canary10Percent5Minutes`) and automatic rollback on alarms.

## Microservices on AWS
- ECS Fargate (or EKS) with one service per context, Service Connect for discovery, an ALB or API Gateway at the edge, and a task role per service.
- Events: EventBridge (domain events) or SNS→SQS fan-out. Database per service (Aurora, DynamoDB).
- Testing: LocalStack in Testcontainers for SQS, SNS, DynamoDB and EventBridge integration tests.
