## Before Fixes

kubectl describe pod -l app=photo-api -n haven
Name:             photo-api-79bbb4455c-dr4pc
Namespace:        haven
Priority:         0
Service Account:  photo-api
Node:             haven-control-plane/192.168.97.3
Start Time:       Sun, 06 Dec 2026 16:08:10 +0530
Labels:           app=photo-api
                  pod-template-hash=79bbb4455c
Annotations:      <none>
Status:           Running
IP:               10.244.0.5
IPs:
  IP:           10.244.0.5
Controlled By:  ReplicaSet/photo-api-79bbb4455c
Containers:
  photo-api:
    Container ID:   containerd://6528128db07f49df806c720fc3e81b1a95418b4c095809f5e2010d2e6275b4de
    Image:          haven/photo-api:dev
    Image ID:       docker.io/library/import-2026-12-06@sha256:dca8fabe098ecefb8e2e46f0f770ce7ca46b8886426d1f95d817ab7346450117
    Port:           8080/TCP
    Host Port:      0/TCP
    State:          Running
      Started:      Sun, 06 Dec 2026 16:10:41 +0530
    Last State:     Terminated
      Reason:       Error
      Exit Code:    137
      Started:      Sun, 06 Dec 2026 16:09:51 +0530
      Finished:     Sun, 06 Dec 2026 16:10:40 +0530
    Ready:          False
    Restart Count:  3
    Liveness:       http-get http://:8080/health delay=5s timeout=1s period=5s #success=1 #failure=3
    Readiness:      http-get http://:8080/health delay=0s timeout=1s period=5s #success=1 #failure=3
    Environment:    <none>
    Mounts:
      /var/run/secrets/kubernetes.io/serviceaccount from kube-api-access-chk6z (ro)
Conditions:
  Type                        Status
  PodReadyToStartContainers   True
  Initialized                 True
  Ready                       False
  ContainersReady             False
  PodScheduled                True
Volumes:
  kube-api-access-chk6z:
    Type:                    Projected (a volume that contains injected data from multiple sources)
    TokenExpirationSeconds:  3607
    ConfigMapName:           kube-root-ca.crt
    Optional:                false
    DownwardAPI:             true
QoS Class:                   BestEffort
Node-Selectors:              <none>
Tolerations:                 node.kubernetes.io/not-ready:NoExecute op=Exists for 300s
                             node.kubernetes.io/unreachable:NoExecute op=Exists for 300s
Events:
  Type     Reason     Age                   From               Message
  ----     ------     ----                  ----               -------
  Normal   Scheduled  2m36s                 default-scheduler  Successfully assigned haven/photo-api-79bbb4455c-dr4pc to haven-control-plane
  Warning  Unhealthy  104s (x3 over 2m35s)  kubelet            Readiness probe failed: Get "http://10.244.0.5:8080/health": dial tcp 10.244.0.5:8080: connect: connection refused
  Warning  Unhealthy  86s (x6 over 2m26s)   kubelet            Liveness probe failed: HTTP probe failed with statuscode: 404
  Warning  Unhealthy  81s (x16 over 2m30s)  kubelet            Readiness probe failed: HTTP probe failed with statuscode: 404
  Normal   Killing    36s (x3 over 2m15s)   kubelet            Container photo-api failed liveness probe, will be restarted
  Normal   Pulled     5s (x4 over 2m35s)    kubelet            Container image "haven/photo-api:dev" already present on machine and can be accessed by the pod
  Normal   Created    5s (x4 over 2m35s)    kubelet            Container created
  Normal   Started    5s (x4 over 2m35s)    kubelet            Container started


## After Fixes


kubectl --context kind-haven -n haven describe pod -l app=photo-api
Name:             photo-api-55fcf8c694-mqbw7
Namespace:        haven
Priority:         0
Service Account:  photo-api
Node:             haven-control-plane/192.168.97.3
Start Time:       Sun, 06 Dec 2026 16:20:56 +0530
Labels:           app=photo-api
                  pod-template-hash=55fcf8c694
Annotations:      <none>
Status:           Running
IP:               10.244.0.6
IPs:
  IP:           10.244.0.6
Controlled By:  ReplicaSet/photo-api-55fcf8c694
Containers:
  photo-api:
    Container ID:   containerd://29e911cb78769477fe51c6afe745f6eec8b5e5e31246c13a891082aab7f0cd40
    Image:          haven/photo-api:dev
    Image ID:       docker.io/library/import-2026-12-06@sha256:dca8fabe098ecefb8e2e46f0f770ce7ca46b8886426d1f95d817ab7346450117
    Port:           8080/TCP
    Host Port:      0/TCP
    State:          Running
      Started:      Sun, 06 Dec 2026 16:20:57 +0530
    Ready:          True
    Restart Count:  0
    Liveness:       http-get http://:8080/healthz delay=5s timeout=1s period=5s #success=1 #failure=3
    Readiness:      http-get http://:8080/ready delay=0s timeout=1s period=5s #success=1 #failure=3
    Environment:    <none>
    Mounts:
      /var/run/secrets/kubernetes.io/serviceaccount from kube-api-access-fkxlv (ro)
Conditions:
  Type                        Status
  PodReadyToStartContainers   True
  Initialized                 True
  Ready                       True
  ContainersReady             True
  PodScheduled                True
Volumes:
  kube-api-access-fkxlv:
    Type:                    Projected (a volume that contains injected data from multiple sources)
    TokenExpirationSeconds:  3607
    ConfigMapName:           kube-root-ca.crt
    Optional:                false
    DownwardAPI:             true
QoS Class:                   BestEffort
Node-Selectors:              <none>
Tolerations:                 node.kubernetes.io/not-ready:NoExecute op=Exists for 300s
                             node.kubernetes.io/unreachable:NoExecute op=Exists for 300s
Events:
  Type     Reason     Age                   From               Message
  ----     ------     ----                  ----               -------
  Normal   Scheduled  11m                   default-scheduler  Successfully assigned haven/photo-api-55fcf8c694-mqbw7 to haven-control-plane
  Normal   Pulled     11m                   kubelet            Container image "haven/photo-api:dev" already present on machine and can be accessed by the pod
  Normal   Created    11m                   kubelet            Container created
  Normal   Started    11m                   kubelet            Container started
  Warning  Unhealthy  11m (x2 over 11m)     kubelet            Readiness probe failed: Get "http://10.244.0.6:8080/ready": dial tcp 10.244.0.6:8080: connect: connection refused
  Warning  Unhealthy  10m                   kubelet            Readiness probe failed: Get "http://10.244.0.6:8080/ready": context deadline exceeded (Client.Timeout exceeded while awaiting headers)
  Warning  Unhealthy  6m10s (x59 over 11m)  kubelet            Readiness probe failed: HTTP probe failed with statuscode: 503
  Warning  Unhealthy  53s (x4 over 10m)     kubelet            Liveness probe failed: Get "http://10.244.0.6:8080/healthz": context deadline exceeded (Client.Timeout exceeded while awaiting headers)