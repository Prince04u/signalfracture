# SIGNALFRACTURE DSL Compiler Service
# Ultra-high complexity DSL compilation with Node.js/TypeScript

FROM node:18-alpine

# Install system dependencies
RUN apk add --no-cache \
    python3 \
    make \
    g++ \
    git

# Set working directory
WORKDIR /app

# Copy package files
COPY ../dsl/package*.json ./

# Install dependencies
RUN npm ci --only=production

# Copy DSL source code
COPY ../dsl/ ./

# Build the DSL compiler
RUN npm run build

# Create non-root user
RUN addgroup -g 1001 -S nodejs
RUN adduser -S dsl -u 1001

# Change ownership of app directory
RUN chown -R dsl:nodejs /app
USER dsl

# Expose port
EXPOSE 3001

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD node healthcheck.js

# Start the DSL compiler service
CMD ["node", "dist/server.js"]
